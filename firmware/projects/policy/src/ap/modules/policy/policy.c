/*
 * policy.c — 학습한 PPO 정책(actor)으로 균형 잡기 (Part 3)
 *
 * 5 ms 마다 관측을 만들어 actor 에 넣고, 나온 행동을 모터 duty 로 낸다.
 * 원본 펌웨어 workspace/software/03-sim-to-real/balance_bot/balance_bot.ino 의 loop() 와 같은 순서.
 *
 *   관측 [pitch, pitch_rate, wheel_vel_left, wheel_vel_right]  (시뮬레이션 _get_obs() 와 같은 순서·단위)
 *     pitch        상보필터, alpha 0.99, dt 는 POLICY_DT 로 고정 (학습 env 와 같은 식)
 *     pitch_rate   자이로 Y [rad/s]
 *     pitch 오프셋 `policy offset <deg>` (기본 0, 리셋하면 0) : 정책에는 pitch - offset 을 넣는다.
 *                  실물 균형점에서 IMU 가 0 이 아닌 값을 읽는 만큼 (세션 17 손 측정 +6 ~ +12°).
 *                  상보필터는 offset 에서 시작해 관측이 0 에서 시작하게 하고, 버튼 시작 각도도 offset 기준.
 *                  넘어짐(POLICY_TIP_RAD)·safety 는 IMU 각도 그대로.
 *     wheel_vel    5 ms 동안의 엔코더 틱 차이 → rad/s
 *     cmd          (sel 5, Part 5) `policy cmd <vel> <yaw>` -1 ~ 1. 학습: vel 1 = 0.25 m/s 앞, yaw 1 = 1.0 rad/s (+ = 왼쪽, 반시계)
 *                  sel 1~4 는 관측 4개라 cmd 를 읽지 않는다. 멈추면(어떤 이유든) 0 으로 돌아간다.
 *                  `policy cmd timeout <ms>` (기본 0 = 끔) : 마지막 cmd 뒤 이 시간이 지나면 0 (Part 6 앱용)
 *   행동 [left, right] → [-1, 1] 로 자른 뒤 x ctrl_to_duty_x10 (기본 ctrl 1 = duty 60 %)
 *     배율 `policy scale <duty%>` (기본 60, 리셋하면 60) : ctrl 1 일 때의 duty.
 *     세션 18 바퀴 든 채 duty 30 % 2초: 실물 약 2600틱, 시뮬레이션 2170틱 → 실물 모터가 약 20 % 빠름.
 *
 * 축·부호·좌우 (docs/hardware.md §4, §5-6) — 사용자 실측
 *   pitch = -atan2(ax, az), pitch_rate = +gy  (2026-11-17)
 *   모터 A(ch0) = 왼쪽, 모터 B(ch1) = 오른쪽, + duty = 앞으로, 엔코더도 앞으로 + (2026-11-23)
 *
 * 시작 (USB 없이) : SW1 또는 외부 버튼(SW2 핀 P1.09, P4-7)을 누르면 POLICY_BTN_DELAY_MS 뒤
 *   |pitch| < 10° 이면 safety 를 풀고 RUN. RUN 중에 누르면 멈춘다.
 *   RUN 동안 50 ms 마다 RAM 에 기록 → 나중에 `policy dump`
 *   상태 LED (P2.09, P2-23) : RUN 이면 켜짐, 아니면 꺼짐 (safety trip·넘어짐으로 멈춰도 꺼진다)
 *
 * 모드
 *   OFF  스레드가 잠듦
 *   DRY  관측·추론만 하고 모터는 0 (sim ↔ real 관측 비교, 추론 시간 측정용)
 *   RUN  모터 구동. safety trip 이나 |pitch| > POLICY_TIP_RAD 면 모터를 세우고 OFF 로
 *        원본처럼 다시 세우면 저절로 시작하지는 않는다 (`policy start` 로 다시 시작)
 *   `policy pid on` 이면 actor 대신 PID (pidForward) 를 같은 관측·루프로 돌린다 (Issue #13)
 */

#include "policy.h"


#ifdef _USE_HW_MOTOR
#include <math.h>
#include <zephyr/drivers/gpio.h>
#include "policy_actor.h"


#define POLICY_PERIOD_MS          5
#define POLICY_DT                 0.005f      // 학습 MJCF timestep (nu54.xml)
#define POLICY_ALPHA              0.99f       // 학습 env 의 alpha
#define POLICY_ENC_TICKS_PER_REV  1496.0f     // 11 PPR x4 x 34
#define POLICY_CTRL_TO_DUTY_X10   600         // ctrl 1.0 = duty 60.0 % (nu54.xml gear 0.165 의 기준)
#define POLICY_TIP_RAD            0.79f       // 원본 TIP_THRESHOLD (45°), safety 와 같은 기준
#define POLICY_IMU_FAIL_HOLD      3           // IMU 를 이 횟수 연속으로 못 읽으면 모터 0 (그 전에는 직전 duty 유지, 3 x 5 ms)
#define POLICY_VEL_AVG_MAX        20          // 바퀴 속도 평균 창 최대 (주기 수, 100 ms)

#define POLICY_BTN                _DEF_BUTTON1      // SW1 (P1.13)
#define POLICY_BTN_EXT            _DEF_BUTTON2      // 외부 버튼 (SW2 핀 P1.09, P4-7). COM = GND, NO = P1.09
#define POLICY_BTN_DELAY_MS       2000        // 버튼을 누른 뒤 세워 잡을 시간
#define POLICY_BTN_START_DEG      10.0f       // 시작할 때 허용하는 |pitch| (safety 가속도 각도)

#define POLICY_LOG_DIV            10          // 10 step (50 ms) 마다 기록
#define POLICY_LOG_MAX            1200        // 50 ms x 1200 = 60 s
#define POLICY_FAST_MAX           400         // 고속 기록: 매 step(5 ms) x 400 = 마지막 2 s (`policy fdump`, 세션 28 진동 계측)

#define POLICY_MOTOR_LEFT         0           // 모터 A
#define POLICY_MOTOR_RIGHT        1           // 모터 B
#define POLICY_WHEEL_R_M          0.0375f     // 바퀴 반지름 (실측 지름 75 mm)
#define POLICY_VHOLD_PERIOD       4           // 바깥 속도 루프 주기 (step, 20 ms)
#define POLICY_MTEST_N            750         // `policy mtest` 샘플 수 (2 ms x 750 = 1.5 s)
#define POLICY_ENC_LEFT           0
#define POLICY_ENC_RIGHT          1

#define DEG_TO_RAD                0.017453293f
#define RAD_TO_DEG                57.29578f
#define TWO_PI                    6.283185307f


typedef enum
{
  MODE_OFF = 0,
  MODE_DRY,
  MODE_RUN,
} policy_mode_t;

static const char *mode_str[] = {"off", "dry", "run"};

// 바퀴 속도 관측을 만드는 방법 (떨림 가설 시험, 2026-11-23 세션 15)
//   raw  5 ms 틱 차이 (원본·학습과 같은 주기). 틱 1개 = 0.84 rad/s
//   avg  최근 vel_avg_n 주기의 틱 합 / (n x 5 ms). 계단이 잘게 쪼개지는 대신 늦어진다
//   zero 정책에 0 을 넣는다 (watch 에는 raw 값을 그대로 보인다)
typedef enum
{
  VEL_RAW = 0,
  VEL_AVG,
  VEL_ZERO,
} vel_mode_t;

static const char *vel_str[] = {"raw", "avg", "zero"};

typedef struct
{
  float    obs[POLICY_OBS_SIZE];                // 정책에 넣은 값
  float    vel_raw[2];                        // 5 ms 틱 차이로 구한 바퀴 속도
  float    action[POLICY_ACTION_SIZE];        // 자르기 전 actor 출력
  int32_t  duty_x10[POLICY_ACTION_SIZE];
  float    accel_pitch;
  float    pitch_comp;                        // 상보필터 각도 (offset 빼기 전, rad)
  float    pitch_kf;                          // 칼만 각도 (offset 빼기 전, rad)
  float    kf_bias;                           // 칼만 자이로 바이어스 (rad/s)
  uint32_t step;
} policy_snap_t;

typedef struct
{
  uint32_t step;
  uint32_t overrun;                           // 5 ms 안에 못 끝나 다음 주기를 놓친 횟수
  uint32_t imu_fail;
  uint32_t imu_fail_run_max;                  // 연속 실패 최대 횟수
  uint32_t period_us_min;
  uint32_t period_us_max;
  uint32_t infer_us_max;
  uint64_t infer_us_sum;
  uint32_t work_us_max;                       // IMU 읽기 + 계산 + 모터 출력
} policy_stat_t;

static volatile policy_mode_t mode      = MODE_OFF;
static volatile uint8_t       model_sel = 2;
static volatile vel_mode_t    vel_mode  = VEL_AVG;      // 세션 15 떨림 시험 뒤 기본값 (raw 는 떨림)
static volatile uint8_t       vel_avg_n = 4;
static const char * volatile  stop_reason = "-";
static volatile float         pitch_offset = 0.0f;      // rad, `policy offset <deg>`
static volatile int32_t       ctrl_to_duty_x10 = POLICY_CTRL_TO_DUTY_X10;  // `policy scale <duty%>`
static volatile float         cmd_vel = 0.0f;           // `policy cmd <vel> <yaw>` (-1 ~ 1, sel 5 만 읽음)
static volatile float         cmd_yaw = 0.0f;
static volatile uint32_t      cmd_timeout_ms = 0;       // 0 = 끔
static volatile int64_t       cmd_last_ms = 0;          // 마지막 `policy cmd` 시각

// 바깥 속도 PI 루프 (세션 28, `policy vhold`): cmd_vel(-1~1) 을 목표 속도(cmd x vmax m/s)로 보고,
// 엔코더 속도와의 차이로 정책에 넣을 cmd 를 만든다. 시뮬레이션(eval_cmd_pi.py): Kp 1.5, Ki 3 이 명령 0 흐름을 0 으로 지우고 기울기에 비례
static volatile bool          vhold_on   = false;
static volatile float         vhold_kp   = 1.5f;
static volatile float         vhold_ki   = 3.0f;
static volatile float         vhold_vmax = 0.06f;       // m/s, cmd 1 일 때 목표 (실물 영향력 약 0.07)
static volatile float         vhold_out  = 0.0f;        // 정책에 넣은 cmd (info 용)
static volatile float         vhold_v    = 0.0f;        // 필터한 속도 m/s (info 용)

// PID 모드 (세션 32, Issue #13, `policy pid`): 정책 대신 고전 제어기로 같은 루프를 돌려 10 Hz 떨림이
// 정책 탓인지 하드웨어 탓인지 가른다. 관측·주기·offset·scale·safety·기록은 정책과 같다.
//   u = kp·θ + ki·∫θ dt + kd·θ' + kx·x + kv·ω   → [-1, 1] → x scale → 두 바퀴 같은 duty
//   θ = pitch - offset [rad], θ' = 자이로 [rad/s], ω = 정책에 넣는 좌우 평균 바퀴 속도 [rad/s] (vel avg),
//   x = RUN 시작부터 좌우 평균 바퀴 각도 [rad] (엔코더). 넘어지는 쪽으로 바퀴를 보내는 부호가 + (kp, kd > 0).
//   x·ω 항은 흐름을 잡는 LQR 식 항으로, 부호도 + (앞으로 흐르면 더 앞으로 밀어 몸을 뒤로 젖힌 뒤 멈춘다).
//   ∫θ 는 ±pid_imax (ctrl) 안으로 자른다 (와인드업 방지). RUN 마다 0 에서 시작.
// 기본 50 / 0 / 1 : 시뮬레이션 (sim_pid_azero.py, 세션 32) 에서 영점 오차 ±0.6° 까지 버팀 (25/1 은 0.6° 에도 넘어짐),
// azero 0.5~1 을 켜면 ±1.1° (와 -1.7°) 까지. 영점 오차 2.9° 이상은 어느 쪽도 1~2 s 에 넘어짐 → offset cal 이 먼저.
// 참고 Instructables (midhun_s): Kp 40, Ki 40, Kd 0.05 [PWM 255/°] = 우리 단위로 약 15, 15, 0.02 (scale 60)
static volatile bool          pid_on   = false;
static volatile float         pid_kp   = 50.0f;
static volatile float         pid_ki   = 0.0f;
static volatile float         pid_kd   = 1.0f;
static volatile float         pid_kx   = 0.0f;
static volatile float         pid_kv   = 0.0f;
static volatile float         pid_imax = 0.5f;          // ki·∫θ 의 한계 (ctrl)
static volatile float         pid_iterm = 0.0f;         // info 용
static volatile float         pid_x     = 0.0f;         // info 용 [rad]

// pitch 추정 (세션 32, Issue #13, `policy est comp|kalman`)
//   comp    상보필터 alpha 0.99 (학습 env 와 같은 식, 기본값). 정책은 이것으로 학습했다
//   kalman  상태 [각도, 자이로 바이어스] 2개 칼만 필터 (TKJ Lauszus 의 Arduino 밸런스 로봇 식, 단위만 rad).
//           예측: 각도 += dt·(자이로 - 바이어스), 갱신: 가속도 각도 atan2 로 보정. 관측 pitch_rate 도 자이로 - 바이어스.
//           Q_angle, Q_bias, R 은 TKJ 기본값을 deg² 로 받아 rad² 로 바꾼다 (`policy est q <qa> <qb> <r>`).
//           각도는 RUN 마다 첫 가속도 각도에서, 바이어스는 RUN 사이에 이어 간다 (센서 성질이라).
//   넘어짐(POLICY_TIP_RAD) 판정은 둘 중 무엇이든 상보필터 각도 그대로 (기존과 같게).
//   주의: 정책(sel 1~5)에 kalman 을 쓰면 학습 때와 관측 동역학이 달라진다 (PID 비교용으로 먼저 쓴다)
typedef enum
{
  EST_COMP = 0,
  EST_KALMAN,
} est_mode_t;

static const char *est_str[] = {"comp", "kalman"};

static volatile est_mode_t    est_mode = EST_COMP;
static volatile float         kf_qa_deg = 0.001f;       // Q_angle [deg²], TKJ 기본
static volatile float         kf_qb_deg = 0.003f;       // Q_bias  [deg²/s²], TKJ 기본
static volatile float         kf_r_deg  = 0.03f;        // R_measure [deg²], TKJ 기본
static float                  kf_angle  = 0.0f;         // rad
static float                  kf_bias   = 0.0f;         // rad/s
static float                  kf_p[2][2];
// 넘어질 때 자이로가 ±250 dps 에 포화되고 가속도 각도도 틀어져 바이어스가 2~4 deg/s 로 망가진 채 다음 RUN 에 남았다
// (세션 32 P1, 실제 바이어스는 정지 시험에서 약 -0.17 deg/s). 그래서 포화·큰 기울기에서는 측정 갱신을 건너뛰고,
// RUN 시작 때 바이어스가 KF_BIAS_RESET_DEG 보다 크면 0 으로 되돌린다
#define KF_GATE_RATE_DPS      200.0f      // |자이로| 이상이면 측정 갱신 안 함 (FS 250 dps)
#define KF_GATE_ANGLE_DEG     45.0f       // |가속도 각도| 이상이면 측정 갱신 안 함 (safety 기울기 한계)
#define KF_BIAS_RESET_DEG     1.0f        // RUN 시작 때 |바이어스| 이보다 크면 0
static uint32_t              kf_gated   = 0;   // 측정 갱신을 건너뛴 step 수 (RUN 마다 0)
static uint32_t              kf_resets  = 0;   // RUN 시작 때 바이어스를 0 으로 되돌린 횟수 (부팅 뒤 누적)

// 영점 보정 (세션 32, 팀원 ESP32 로봇의 "영점 3.1°, 자동 보정 +0.4°" 방식, 같은 모터)
//   영점      = `policy offset` (정적 균형점의 IMU 각도). `policy offset cal` 은 손으로 균형점에 잡고 있는 1 s 동안
//               safety 가속도 pitch 평균으로 정한다.
//   자동 보정 = RUN 중 바퀴가 흐르는 쪽으로 기울기 목표를 천천히 옮긴다 (`policy azero <rate> [max]`).
//               az += -rate·ω·dt [deg] (ω = 좌우 평균 바퀴 속도 rad/s, rate = deg / 바퀴 rad), ±max 로 자름.
//               관측 θ = pitch - offset - az. 앞으로 흐르면 목표를 뒤로 → 균형점 오차를 스스로 지운다.
//               PID 에서는 kx = kp·rate·(π/180) 인 바퀴 위치 항과 같은 식이다 (보정량을 각도로 보이는 점만 다름).
//               정책(sel 1~5)에도 같은 관측으로 들어간다 (offset 을 RUN 중 바꾸는 셈, 실험용).
//   az 는 RUN 마다 0 에서 시작. rate 0 = 끔 (기본).
static volatile float         az_rate = 0.0f;           // deg per wheel rad
static volatile float         az_max  = 5.0f;           // deg
static volatile float         az_deg  = 0.0f;           // 지금 보정량 (info 용)

static policy_snap_t   snap;
static policy_stat_t   stat;
static struct k_spinlock snap_lock;

// RUN 기록 (int16 로 줄여 RAM 22 KB)
typedef struct
{
  int16_t pitch_mrad;
  int16_t rate_mrad;
  int16_t vel_x100[2];        // 정책에 넣은 값
  int16_t raw_x100[2];
  int16_t duty_x10[2];
  int16_t cmd_x100[2];        // 정책에 넣은 cmd_vel, cmd_yaw (sel 5)
} policy_log_t;

typedef struct
{
  int16_t pitch_mrad;
  int16_t rate_mrad;
  int16_t act_x1000[2];       // 자르기 전 actor 출력
  int16_t vel_x100[2];        // 정책에 넣은 바퀴 속도
  int16_t dtick[2];           // 이번 step 엔코더 틱 증가
} policy_fast_t;

static policy_fast_t fast_buf[POLICY_FAST_MAX];
static uint32_t      fast_cnt = 0;

static policy_log_t log_buf[POLICY_LOG_MAX];
static uint32_t     log_cnt   = 0;              // 지금까지 쓴 개수 (POLICY_LOG_MAX 를 넘으면 앞을 덮음)
static uint32_t     log_start = 0;              // 기록을 시작한 step (dump 의 ms 계산)

static const struct gpio_dt_spec status_led = GPIO_DT_SPEC_GET(DT_PATH(zephyr_user), status_led_gpios);

static K_SEM_DEFINE(start_sem, 0, 1);
static K_THREAD_STACK_DEFINE(btn_stack, 1024);
static struct k_thread btn_thread;
static void policyBtnThread(void *arg1, void *arg2, void *arg3);
static K_THREAD_STACK_DEFINE(policy_stack, _HW_DEF_RTOS_THREAD_MEM_POLICY);
static struct k_thread policy_thread;

static void policyThread(void *arg1, void *arg2, void *arg3);
#ifdef _USE_HW_CLI
static void cliPolicy(cli_args_t *args);
#endif




bool policyInit(void)
{
  k_tid_t tid;

  tid = k_thread_create(&policy_thread, policy_stack, K_THREAD_STACK_SIZEOF(policy_stack),
                        policyThread, NULL, NULL, NULL,
                        _HW_DEF_RTOS_THREAD_PRI_POLICY, K_FP_REGS, K_NO_WAIT);
  k_thread_name_set(tid, "policy");

  tid = k_thread_create(&btn_thread, btn_stack, K_THREAD_STACK_SIZEOF(btn_stack),
                        policyBtnThread, NULL, NULL, NULL,
                        _HW_DEF_RTOS_THREAD_PRI_CLI + 1, 0, K_NO_WAIT);
  k_thread_name_set(tid, "policy_btn");

#ifdef _USE_HW_CLI
  cliAdd("policy", cliPolicy);
#endif

  return tid != NULL;
}

static void actorForward(uint8_t sel, const float *obs, float *action)
{
  if      (sel == 1) actorPhase1Forward(obs, action);
  else if (sel == 3) actorDrForward(obs, action);
  else if (sel == 4) actorDr2Forward(obs, action);
  else if (sel == 5) actorCmdForward(obs, action);
  else               actorPhase2Forward(obs, action);
}

// info·dump 첫 줄의 모델 이름 ("phase5" 또는 PID 모드면 "pid"). 스크립트는 '^model' 줄을 찾는다
static const char *modelName(void)
{
  static char name[12];

  if (pid_on) return "pid";
  snprintf(name, sizeof(name), "phase%d", model_sel);
  return name;
}

static inline uint32_t cycToUs(uint32_t cyc)
{
  return (uint32_t)k_cyc_to_us_floor64(cyc);
}

static float clampf(float v, float lo, float hi)
{
  return v < lo ? lo : (v > hi ? hi : v);
}

// 칼만 필터 한 step (TKJ Kalman.cpp 와 같은 순서). 갱신된 각도를 돌려주고 *rate_out 에 바이어스를 뺀 각속도
static float kalmanStep(float acc_angle, float gyro_rate, float dt, float *rate_out)
{
  const float d2r2 = DEG_TO_RAD * DEG_TO_RAD;
  float qa = kf_qa_deg * d2r2;
  float qb = kf_qb_deg * d2r2;
  float r  = kf_r_deg  * d2r2;
  float rate = gyro_rate - kf_bias;

  kf_angle += dt * rate;
  kf_p[0][0] += dt * (dt * kf_p[1][1] - kf_p[0][1] - kf_p[1][0] + qa);
  kf_p[0][1] -= dt * kf_p[1][1];
  kf_p[1][0] -= dt * kf_p[1][1];
  kf_p[1][1] += qb * dt;

  if (fabsf(gyro_rate) > KF_GATE_RATE_DPS * DEG_TO_RAD || fabsf(acc_angle) > KF_GATE_ANGLE_DEG * DEG_TO_RAD)
  {
    kf_gated++;                       // 포화·넘어짐: 예측만 (바이어스는 그대로)
    *rate_out = rate;
    return kf_angle;
  }

  float sk = kf_p[0][0] + r;
  float k0 = kf_p[0][0] / sk;
  float k1 = kf_p[1][0] / sk;
  float y  = acc_angle - kf_angle;

  kf_angle += k0 * y;
  kf_bias  += k1 * y;

  float p00 = kf_p[0][0];
  float p01 = kf_p[0][1];

  kf_p[0][0] -= k0 * p00;
  kf_p[0][1] -= k0 * p01;
  kf_p[1][0] -= k1 * p00;
  kf_p[1][1] -= k1 * p01;

  *rate_out = gyro_rate - kf_bias;
  return kf_angle;
}

// PID 모드 한 step. integ 는 호출한 쪽이 RUN 마다 0 으로 둔다. 두 바퀴 같은 출력 (자르기 전 값).
static void pidForward(const float *obs, float x, float *integ, float *action)
{
  float imax = pid_ki > 0.0f ? pid_imax / pid_ki : 0.0f;
  float u;

  *integ = clampf(*integ + obs[0] * POLICY_DT, -imax, imax);
  u = pid_kp * obs[0] + pid_ki * (*integ) + pid_kd * obs[1]
    + pid_kx * x + pid_kv * 0.5f * (obs[2] + obs[3]);
  pid_iterm = pid_ki * (*integ);
  pid_x     = x;
  action[0] = u;
  action[1] = u;
}

static void policyStop(const char *reason)
{
  mode = MODE_OFF;
  motorSetX10(POLICY_MOTOR_LEFT, 0);
  motorSetX10(POLICY_MOTOR_RIGHT, 0);
  cmd_vel     = 0.0f;   // 다음 시작이 남은 명령으로 달려 나가지 않게
  cmd_yaw     = 0.0f;
  stop_reason = reason;
}

static bool policyStart(policy_mode_t new_mode)
{
  if (mode != MODE_OFF) return false;

  log_cnt   = 0;
  log_start = 0;
  memset(&stat, 0, sizeof(stat));
  stat.period_us_min = UINT32_MAX;
  stop_reason = "-";
  mode        = new_mode;
  k_sem_give(&start_sem);
  return true;
}

void policyThread(void *arg1, void *arg2, void *arg3)
{
  moduleWaitReady();

  while (1)
  {
    // 시작할 때마다 시뮬레이션 reset() 과 같이 pitch 를 0 에서 시작한다.
    float    pitch     = 0.0f;
    int32_t  prev_l    = encGetCount(POLICY_ENC_LEFT);
    int32_t  prev_r    = encGetCount(POLICY_ENC_RIGHT);
    uint32_t prev_cyc  = k_cycle_get_32();
    int64_t  next      = k_uptime_get();
    bool     first     = true;
    int32_t  hist_l[POLICY_VEL_AVG_MAX + 1];    // 최근 엔코더 값 (hist[0] = 가장 최근)
    int32_t  hist_r[POLICY_VEL_AVG_MAX + 1];
    uint32_t hist_cnt  = 0;
    uint32_t imu_miss  = 0;                     // 연속 IMU 실패 횟수 (자이로 적분 dt 보정)

    k_sem_take(&start_sem, K_FOREVER);

    prev_l   = encGetCount(POLICY_ENC_LEFT);
    prev_r   = encGetCount(POLICY_ENC_RIGHT);
    prev_cyc = k_cycle_get_32();
    next     = k_uptime_get();
    for (int i=0; i<=POLICY_VEL_AVG_MAX; i++)
    {
      hist_l[i] = prev_l;
      hist_r[i] = prev_r;
    }
    hist_cnt = 1;
    pitch    = pitch_offset;    // 관측 (pitch - offset) 이 0 에서 시작
    bool  kf_first = true;      // 칼만 각도는 첫 가속도 각도에서 시작 (바이어스는 이어 감)
    float pitch_kf = 0.0f;

    fast_cnt = 0;
    int32_t enc0_l    = prev_l; // PID 의 바퀴 위치 x 기준 (RUN 시작)
    int32_t enc0_r    = prev_r;
    float   pid_integ = 0.0f;   // PID ∫θ (RUN 마다 0)
    pid_iterm = 0.0f;
    pid_x     = 0.0f;
    az_deg    = 0.0f;
    float vh_integ = 0.0f;      // 바깥 속도 루프 상태 (RUN 마다 0 에서 시작)
    float vh_vf    = 0.0f;
    vhold_out = 0.0f;
    vhold_v   = 0.0f;

    while (mode != MODE_OFF)
    {
      uint32_t   t0 = k_cycle_get_32();
      imu_data_t d;
      float      obs[POLICY_OBS_SIZE];
      float      action[POLICY_ACTION_SIZE];
      int32_t    duty_x10[POLICY_ACTION_SIZE] = {0, 0};
      float      accel_pitch;

      // 실제 주기 (학습은 POLICY_DT 로 고정)
      if (!first)
      {
        uint32_t period = cycToUs(t0 - prev_cyc);

        if (period < stat.period_us_min) stat.period_us_min = period;
        if (period > stat.period_us_max) stat.period_us_max = period;
      }
      prev_cyc = t0;
      first    = false;

      if (!(imuUpdate() && imuGetData(&d)))
      {
        stat.imu_fail++;
        imu_miss++;
        if (imu_miss > stat.imu_fail_run_max) stat.imu_fail_run_max = imu_miss;
        // 한두 번 실패는 직전 duty 를 그대로 둔다 (갑자기 0 이 되면 그 자체로 넘어짐)
        if (mode == MODE_RUN && imu_miss >= POLICY_IMU_FAIL_HOLD)
        {
          motorSetX10(POLICY_MOTOR_LEFT, 0);
          motorSetX10(POLICY_MOTOR_RIGHT, 0);
        }
        goto next_step;
      }

      // 관측 (학습 env _get_obs() 와 같은 식)
      float pitch_rate = ((float)d.gy_mdps / 1000.0f) * DEG_TO_RAD;

      accel_pitch = -atan2f((float)d.ax_mg, (float)d.az_mg);
      // 못 읽은 step 만큼 자이로를 더 적분한다 (실패가 없으면 POLICY_DT 그대로)
      {
        float dt_imu = POLICY_DT * (float)(1 + imu_miss);
        float rate_kf;

        pitch = POLICY_ALPHA * (pitch + pitch_rate * dt_imu) + (1.0f - POLICY_ALPHA) * accel_pitch;

        // 칼만은 고를 때와 상관없이 늘 돌려 info 에서 두 값을 비교할 수 있게 한다
        if (kf_first)
        {
          kf_angle = accel_pitch;
          kf_p[0][0] = 0.0f; kf_p[0][1] = 0.0f;
          kf_p[1][0] = 0.0f; kf_p[1][1] = 0.0f;
          kf_gated = 0;
          if (fabsf(kf_bias) > KF_BIAS_RESET_DEG * DEG_TO_RAD)
          {
            kf_bias = 0.0f;
            kf_resets++;
          }
          kf_first = false;
        }
        pitch_kf = kalmanStep(accel_pitch, pitch_rate, dt_imu, &rate_kf);
        if (est_mode == EST_KALMAN) pitch_rate = rate_kf;
      }
      imu_miss    = 0;

      int32_t enc_l = encGetCount(POLICY_ENC_LEFT);
      int32_t enc_r = encGetCount(POLICY_ENC_RIGHT);

      for (int i=POLICY_VEL_AVG_MAX; i>0; i--)
      {
        hist_l[i] = hist_l[i - 1];
        hist_r[i] = hist_r[i - 1];
      }
      hist_l[0] = enc_l;
      hist_r[0] = enc_r;
      if (hist_cnt < POLICY_VEL_AVG_MAX) hist_cnt++;

      float vel_raw_l = (float)(enc_l - prev_l) * (TWO_PI / POLICY_ENC_TICKS_PER_REV) / POLICY_DT;
      float vel_raw_r = (float)(enc_r - prev_r) * (TWO_PI / POLICY_ENC_TICKS_PER_REV) / POLICY_DT;

      prev_l = enc_l;
      prev_r = enc_r;

      obs[0] = (est_mode == EST_KALMAN ? pitch_kf : pitch) - pitch_offset;
      obs[1] = pitch_rate;
      if (vel_mode == VEL_AVG)
      {
        // 시작 직후에는 쌓인 만큼만 쓴다
        uint32_t n = vel_avg_n < hist_cnt ? vel_avg_n : hist_cnt;

        obs[2] = (float)(hist_l[0] - hist_l[n]) * (TWO_PI / POLICY_ENC_TICKS_PER_REV) / (POLICY_DT * (float)n);
        obs[3] = (float)(hist_r[0] - hist_r[n]) * (TWO_PI / POLICY_ENC_TICKS_PER_REV) / (POLICY_DT * (float)n);
      }
      else if (vel_mode == VEL_ZERO)
      {
        obs[2] = 0.0f;
        obs[3] = 0.0f;
      }
      else
      {
        obs[2] = vel_raw_l;
        obs[3] = vel_raw_r;
      }

      // 자동 영점 보정 (RUN 중에만 쌓는다)
      if (az_rate > 0.0f)
      {
        if (mode == MODE_RUN)
        {
          float w = 0.5f * (obs[2] + obs[3]);

          az_deg = clampf(az_deg - az_rate * w * POLICY_DT, -az_max, az_max);
        }
        obs[0] -= az_deg * DEG_TO_RAD;
      }

      // 명령 (sel 5 만 읽는다). timeout 이 켜져 있고 마지막 cmd 뒤 그 시간이 지나면 0
      if (cmd_timeout_ms > 0 && (k_uptime_get() - cmd_last_ms) > (int64_t)cmd_timeout_ms)
      {
        cmd_vel = 0.0f;
        cmd_yaw = 0.0f;
      }
      {
        float pcmd = cmd_vel;

        if (vhold_on && model_sel == 5)
        {
          if (mode == MODE_RUN)
          {
            if ((stat.step % POLICY_VHOLD_PERIOD) == 0)
            {
              float vm  = POLICY_WHEEL_R_M * 0.5f * (obs[2] + obs[3]);
              float err;

              vh_vf    += 0.3f * (vm - vh_vf);
              err       = cmd_vel * vhold_vmax - vh_vf;
              vh_integ  = clampf(vh_integ + vhold_ki * err * (POLICY_DT * POLICY_VHOLD_PERIOD), -1.0f, 1.0f);
              vhold_out = clampf(vhold_kp * err + vh_integ, -1.0f, 1.0f);
              vhold_v   = vh_vf;
            }
          }
          else
          {
            vh_integ = 0.0f;
            vh_vf    = 0.0f;
            vhold_out = 0.0f;
            vhold_v   = 0.0f;
          }
          pcmd = vhold_out;
        }
        obs[4] = pcmd;
      }
      obs[5] = cmd_yaw;

      // 추론
      uint32_t ti = k_cycle_get_32();
      if (pid_on)
      {
        float x = 0.5f * (float)((enc_l - enc0_l) + (enc_r - enc0_r)) * (TWO_PI / POLICY_ENC_TICKS_PER_REV);

        pidForward(obs, x, &pid_integ, action);
      }
      else
      {
        actorForward(model_sel, obs, action);
      }
      uint32_t infer = cycToUs(k_cycle_get_32() - ti);

      stat.infer_us_sum += infer;
      if (infer > stat.infer_us_max) stat.infer_us_max = infer;

      for (int i=0; i<POLICY_ACTION_SIZE; i++)
      {
        duty_x10[i] = (int32_t)lroundf(clampf(action[i], -1.0f, 1.0f) * (float)ctrl_to_duty_x10);
      }

      // 모터
      if (mode == MODE_RUN)
      {
        if (safetyIsTrip())
        {
          policyStop("safety trip");
        }
        else if (fabsf(pitch) > POLICY_TIP_RAD)
        {
          policyStop("tip");
        }
        else
        {
          motorSetX10(POLICY_MOTOR_LEFT,  duty_x10[0]);
          motorSetX10(POLICY_MOTOR_RIGHT, duty_x10[1]);
        }
      }

      {
        k_spinlock_key_t key = k_spin_lock(&snap_lock);

        memcpy(snap.obs, obs, sizeof(obs));
        snap.vel_raw[0] = vel_raw_l;
        snap.vel_raw[1] = vel_raw_r;
        memcpy(snap.action, action, sizeof(action));
        memcpy(snap.duty_x10, duty_x10, sizeof(duty_x10));
        snap.accel_pitch = accel_pitch;
        snap.pitch_comp  = pitch;
        snap.pitch_kf    = pitch_kf;
        snap.kf_bias     = kf_bias;
        snap.step        = stat.step;
        k_spin_unlock(&snap_lock, key);
      }

      if (mode == MODE_RUN)
      {
        policy_fast_t *f = &fast_buf[fast_cnt % POLICY_FAST_MAX];

        f->pitch_mrad    = (int16_t)lroundf(obs[0] * 1000.0f);
        f->rate_mrad     = (int16_t)clampf(obs[1] * 1000.0f, -32000.0f, 32000.0f);
        f->act_x1000[0]  = (int16_t)lroundf(clampf(action[0], -3.0f, 3.0f) * 1000.0f);
        f->act_x1000[1]  = (int16_t)lroundf(clampf(action[1], -3.0f, 3.0f) * 1000.0f);
        f->vel_x100[0]   = (int16_t)lroundf(obs[2] * 100.0f);
        f->vel_x100[1]   = (int16_t)lroundf(obs[3] * 100.0f);
        f->dtick[0]      = (int16_t)(hist_l[0] - hist_l[1]);
        f->dtick[1]      = (int16_t)(hist_r[0] - hist_r[1]);
        fast_cnt++;
      }

      if (mode == MODE_RUN && (stat.step % POLICY_LOG_DIV) == 0)
      {
        policy_log_t *p = &log_buf[log_cnt % POLICY_LOG_MAX];

        if (log_cnt == 0) log_start = stat.step;
        p->pitch_mrad  = (int16_t)lroundf(obs[0] * 1000.0f);
        p->rate_mrad   = (int16_t)clampf(obs[1] * 1000.0f, -32000.0f, 32000.0f);
        p->vel_x100[0] = (int16_t)lroundf(obs[2] * 100.0f);
        p->vel_x100[1] = (int16_t)lroundf(obs[3] * 100.0f);
        p->raw_x100[0] = (int16_t)lroundf(vel_raw_l * 100.0f);
        p->raw_x100[1] = (int16_t)lroundf(vel_raw_r * 100.0f);
        p->duty_x10[0] = (int16_t)duty_x10[0];
        p->duty_x10[1] = (int16_t)duty_x10[1];
        p->cmd_x100[0] = (int16_t)lroundf(obs[4] * 100.0f);
        p->cmd_x100[1] = (int16_t)lroundf(obs[5] * 100.0f);
        log_cnt++;
      }

next_step:
      stat.step++;
      {
        uint32_t work = cycToUs(k_cycle_get_32() - t0);

        if (work > stat.work_us_max) stat.work_us_max = work;
      }

      next += POLICY_PERIOD_MS;
      if (k_uptime_get() >= next)
      {
        // 늦었다. 밀린 주기를 따라잡으려 연달아 돌지 않고 지금부터 다시 센다.
        stat.overrun++;
        next = k_uptime_get();
      }
      k_sleep(K_TIMEOUT_ABS_MS(next));
    }

    if (mode == MODE_OFF)
    {
      logPrintf("[  ] policy stop : %s\n", stop_reason);
    }
  }
}




// SW1·외부 버튼 : 꺼져 있으면 POLICY_BTN_DELAY_MS 뒤 시작, 돌고 있으면 정지. USB 없이 시험할 때 쓴다.
// 상태 LED 도 여기서 20 ms 마다 mode 에 맞춘다 (어디서 멈췄든 따라간다).
void policyBtnThread(void *arg1, void *arg2, void *arg3)
{
  bool prev = false;
  bool led_ok;

  led_ok = gpio_is_ready_dt(&status_led) &&
           gpio_pin_configure_dt(&status_led, GPIO_OUTPUT_INACTIVE) == 0;
  logPrintf("[%s] policy status led (P2.09)\n", led_ok ? "OK" : "E_");

  moduleWaitReady();

  while (1)
  {
    bool cur = buttonGetPressed(POLICY_BTN) || buttonGetPressed(POLICY_BTN_EXT);

    if (cur && !prev)
    {
      if (mode != MODE_OFF)
      {
        policyStop("button");
      }
      else
      {
        k_msleep(POLICY_BTN_DELAY_MS);
        if (fabsf(safetyGetPitch() - pitch_offset * RAD_TO_DEG) < POLICY_BTN_START_DEG)
        {
          safetyReset();
          k_msleep(50);       // safety 가 다시 trip 하는지 한 번 본다
          if (!safetyIsTrip())
          {
            policyStart(MODE_RUN);
            logPrintf("[  ] policy start : button, %s\n", modelName());
          }
        }
        else
        {
          stop_reason = "button: tilted";
          logPrintf("[  ] policy button : tilted %d deg\n", (int)safetyGetPitch());
        }
      }
    }
    prev = cur;

    if (led_ok)
    {
      gpio_pin_set_dt(&status_led, mode == MODE_RUN);
    }
    k_msleep(20);
  }
}




#ifdef _USE_HW_CLI

// 부호가 남도록 정수 + 소수 자릿수로 찍는다 (printf 에 float 지원 없음).
static const char *fmtF(char *buf, size_t len, float v, int digits)
{
  int32_t scale = 1;

  for (int i=0; i<digits; i++) scale *= 10;

  int32_t t = (int32_t)lroundf(v * (float)scale);
  int32_t a = t < 0 ? -t : t;

  if (digits == 0)
    snprintf(buf, len, "%s%d", t < 0 ? "-" : "", (int)a);
  else
    snprintf(buf, len, "%s%d.%0*d", t < 0 ? "-" : "", (int)(a / scale), digits, (int)(a % scale));
  return buf;
}

static void getSnap(policy_snap_t *p)
{
  k_spinlock_key_t key = k_spin_lock(&snap_lock);

  *p = snap;
  k_spin_unlock(&snap_lock, key);
}

static void printSnapHeader(void)
{
  // vel_l/r : 정책에 넣은 값, raw_l/r : 5 ms 틱 차이
  cliPrintf("%8s %8s %8s %8s %8s %6s %6s %8s %8s %6s %6s %6s %6s\n",
            "ms", "pitch", "rate", "vel_l", "vel_r", "raw_l", "raw_r", "act_l", "act_r", "duty_l", "duty_r", "cmd_v", "cmd_y");
}

static void printSnap(const policy_snap_t *p)
{
  char b[12][16];

  cliPrintf("%8u %8s %8s %8s %8s %6s %6s %8s %8s %6s %6s %6s %6s\n",
            (unsigned)(p->step * POLICY_PERIOD_MS),
            fmtF(b[0], 16, p->obs[0], 3),
            fmtF(b[1], 16, p->obs[1], 3),
            fmtF(b[2], 16, p->obs[2], 2),
            fmtF(b[3], 16, p->obs[3], 2),
            fmtF(b[8], 16, p->vel_raw[0], 2),
            fmtF(b[9], 16, p->vel_raw[1], 2),
            fmtF(b[4], 16, p->action[0], 3),
            fmtF(b[5], 16, p->action[1], 3),
            fmtF(b[6], 16, (float)p->duty_x10[0] / 10.0f, 1),
            fmtF(b[7], 16, (float)p->duty_x10[1] / 10.0f, 1),
            fmtF(b[10], 16, p->obs[4], 2),
            fmtF(b[11], 16, p->obs[5], 2));
}

static void printCmd(void)
{
  char b[2][16];

  cliPrintf("cmd vel %s yaw %s (%s), timeout %u ms\n",
            fmtF(b[0], 16, cmd_vel, 2), fmtF(b[1], 16, cmd_yaw, 2),
            model_sel == POLICY_MODEL_CMD ? "used" : "ignored by this model", (unsigned)cmd_timeout_ms);
  if (vhold_on) cliPrintf("vhold on (cmd = target speed, vmax %d mm/s)\n", (int)lroundf(vhold_vmax * 1000.0f));
}

static void printPid(void)
{
  char b[8][16];

  cliPrintf("pid %s, kp %s ki %s kd %s kx %s kv %s, imax %s, iterm %s, x %s rad\n", pid_on ? "on" : "off",
            fmtF(b[0], 16, pid_kp, 2), fmtF(b[1], 16, pid_ki, 2), fmtF(b[2], 16, pid_kd, 3),
            fmtF(b[3], 16, pid_kx, 3), fmtF(b[4], 16, pid_kv, 3), fmtF(b[5], 16, pid_imax, 2),
            fmtF(b[6], 16, pid_iterm, 3), fmtF(b[7], 16, pid_x, 2));
}

static void printAzero(void)
{
  char b[3][16];

  if (az_rate <= 0.0f) { cliPrintf("azero off\n"); return; }
  cliPrintf("azero rate %s deg/rad, max %s deg, now %s deg\n", fmtF(b[0], 16, az_rate, 3),
            fmtF(b[1], 16, az_max, 1), fmtF(b[2], 16, az_deg, 2));
}

static void printEst(const policy_snap_t *s)
{
  char b[6][16];

  cliPrintf("est %s, comp %s kalman %s deg, gyro bias %s deg/s, q %s %s r %s (deg^2)\n", est_str[est_mode],
            fmtF(b[0], 16, s->pitch_comp * RAD_TO_DEG, 2), fmtF(b[1], 16, s->pitch_kf * RAD_TO_DEG, 2),
            fmtF(b[2], 16, s->kf_bias * RAD_TO_DEG, 3),
            fmtF(b[3], 16, kf_qa_deg, 4), fmtF(b[4], 16, kf_qb_deg, 4), fmtF(b[5], 16, kf_r_deg, 4));
  cliPrintf("kalman gated %u steps (|gyro| > %d dps or |accel| > %d deg), bias resets %u\n", (unsigned)kf_gated,
            (int)KF_GATE_RATE_DPS, (int)KF_GATE_ANGLE_DEG, (unsigned)kf_resets);
}

static void printInfo(void)
{
  policy_snap_t s;
  char b[16];

  getSnap(&s);
  cliPrintf("model %s, mode %s, last stop %s\n", modelName(), mode_str[mode], stop_reason);
  if (pid_on) printPid();
  if (vel_mode == VEL_AVG) cliPrintf("vel avg %d (%d ms)\n", vel_avg_n, vel_avg_n * POLICY_PERIOD_MS);
  else                     cliPrintf("vel %s\n", vel_str[vel_mode]);
  cliPrintf("step %u, overrun %u, imu fail %u (run max %u)\n", (unsigned)stat.step, (unsigned)stat.overrun,
            (unsigned)stat.imu_fail, (unsigned)stat.imu_fail_run_max);
  cliPrintf("period %u ~ %u us, work max %u us\n",
            (unsigned)(stat.period_us_min == UINT32_MAX ? 0 : stat.period_us_min),
            (unsigned)stat.period_us_max, (unsigned)stat.work_us_max);
  cliPrintf("infer avg %s us, max %u us\n",
            fmtF(b, sizeof(b), stat.step ? (float)stat.infer_us_sum / (float)stat.step : 0.0f, 1),
            (unsigned)stat.infer_us_max);
  cliPrintf("accel pitch %s rad\n", fmtF(b, sizeof(b), s.accel_pitch, 3));
  printEst(&s);
  cliPrintf("pitch offset %s deg\n", fmtF(b, sizeof(b), pitch_offset * RAD_TO_DEG, 1));
  printAzero();
  cliPrintf("ctrl scale 1 = duty %d %%\n", (int)(ctrl_to_duty_x10 / 10));
  printCmd();
  printSnapHeader();
  printSnap(&s);
}

// 정지 상태 추론 시험 : ONNX(onnxruntime) 로 구한 값과 비교한다 (2026-11-23, 세션 15).
static void runTest(uint32_t repeat)
{
  // 마지막 두 열(cmd)은 sel 5 만 읽는다 (sel 1~4 기준값은 앞 4개만으로 구한 그대로)
  static const float test_obs[5][POLICY_OBS_SIZE] = {
    { 0.00f,  0.0f,  0.0f, 0.0f, 0.0f,  0.0f},
    { 0.10f,  0.0f,  0.0f, 0.0f, 0.0f,  0.0f},
    {-0.10f,  0.0f,  0.0f, 0.0f, 0.0f,  0.0f},
    { 0.05f,  0.5f,  1.0f, 1.0f, 0.5f,  0.0f},
    { 0.00f, -0.3f, -2.0f, 3.0f, 0.0f, -1.0f},
  };
  static const float ref[POLICY_MODEL_MAX][5][POLICY_ACTION_SIZE] = {
    {{ 0.04430f,  0.08889f}, { 0.27906f,  0.36005f}, {-0.19263f, -0.18759f},
     { 0.63721f,  0.74041f}, {-0.08843f, -0.04331f}},
    {{ 0.01931f,  0.02575f}, { 0.32094f,  0.29906f}, {-0.27946f, -0.24170f},
     { 0.59209f,  0.59308f}, { 0.41244f, -0.45133f}},
    {{-0.02319f, -0.01432f}, { 0.21799f,  0.21624f}, {-0.27852f, -0.25085f},
     { 0.60937f,  0.61324f}, { 0.11829f, -0.02545f}},   // sel 3 : Part 4 DR phase 7 (2026-11-29)
    {{-0.06244f, -0.02756f}, { 0.09997f,  0.10925f}, {-0.19821f, -0.14528f},
     { 0.78599f,  0.78438f}, { 0.33601f, -0.02115f}},   // sel 4 : Part 4 DR phase 9b2 (2026-11-29)
    {{-0.07331f, -0.05893f}, { 0.25043f,  0.29096f}, {-0.38463f, -0.39042f},
     { 0.49940f,  0.55242f}, { 0.30459f, -0.95837f}},   // sel 5 : Part 5 cmd phase 10 (2026-11-29)
  };

  for (uint8_t sel = 1; sel <= POLICY_MODEL_MAX; sel++)
  {
    float    max_err = 0.0f;
    char     b[4][16];

    cliPrintf("phase%d : obs -> action (onnx)\n", sel);
    for (int i=0; i<5; i++)
    {
      float a[POLICY_ACTION_SIZE];

      actorForward(sel, test_obs[i], a);
      for (int k=0; k<POLICY_ACTION_SIZE; k++)
      {
        float e = fabsf(a[k] - ref[sel - 1][i][k]);

        if (e > max_err) max_err = e;
      }
      cliPrintf("  %d : %8s %8s  (%8s %8s)\n", i,
                fmtF(b[0], 16, a[0], 5), fmtF(b[1], 16, a[1], 5),
                fmtF(b[2], 16, ref[sel - 1][i][0], 5), fmtF(b[3], 16, ref[sel - 1][i][1], 5));
    }

    float    a[POLICY_ACTION_SIZE];
    uint32_t t0 = k_cycle_get_32();

    for (uint32_t r=0; r<repeat; r++)
    {
      actorForward(sel, test_obs[r % 5], a);
    }
    uint32_t us = cycToUs(k_cycle_get_32() - t0);

    cliPrintf("  max err %s, %u runs %u us -> %s us/run\n",
              fmtF(b[0], 16, max_err, 6), (unsigned)repeat, (unsigned)us,
              fmtF(b[1], 16, (float)us / (float)repeat, 2));
  }
}

void cliPolicy(cli_args_t *args)
{
  bool ret = false;


  if (args->argc == 1 && args->isStr(0, "info") == true)
  {
    printInfo();
    ret = true;
  }

  if (args->argc >= 1 && args->isStr(0, "test") == true)
  {
    runTest(args->argc == 2 ? (uint32_t)args->getData(1) : 1000);
    ret = true;
  }

  if (args->argc == 2 && args->isStr(0, "sel") == true)
  {
    int32_t sel = args->getData(1);

    if (mode != MODE_OFF)
    {
      cliPrintf("stop first\n");
    }
    else if (sel >= 1 && sel <= POLICY_MODEL_MAX)
    {
      model_sel = (uint8_t)sel;
      cliPrintf("model phase%d\n", model_sel);
    }
    else
    {
      cliPrintf("sel 1|2|3|4|5\n");
    }
    ret = true;
  }

  // policy vel raw|avg n|zero : 바퀴 속도 관측을 만드는 방법
  if (args->argc >= 2 && args->isStr(0, "vel") == true)
  {
    if (args->isStr(1, "raw") == true)
    {
      vel_mode = VEL_RAW;
    }
    else if (args->isStr(1, "zero") == true)
    {
      vel_mode = VEL_ZERO;
    }
    else if (args->isStr(1, "avg") == true)
    {
      int32_t n = args->argc >= 3 ? args->getData(2) : 4;

      if (n < 1) n = 1;
      if (n > POLICY_VEL_AVG_MAX) n = POLICY_VEL_AVG_MAX;
      vel_avg_n = (uint8_t)n;
      vel_mode  = VEL_AVG;
    }
    cliPrintf("vel %s", vel_str[vel_mode]);
    if (vel_mode == VEL_AVG) cliPrintf(" %d (%d ms)", vel_avg_n, vel_avg_n * POLICY_PERIOD_MS);
    cliPrintf("\n");
    ret = true;
  }

  // policy offset [deg] : 정책에 넣기 전에 pitch 에서 뺄 값 (실물 균형점의 IMU 각도)
  if (args->argc >= 1 && args->argc <= 2 && args->isStr(0, "offset") == true)
  {
    char b[16];

    if (args->argc == 2 && args->isStr(1, "cal") == true)
    {
      // 손으로 균형점에 잡고 있는 동안 1 s (10 ms x 100) 가속도 pitch 평균 → offset
      float sum = 0.0f, sum2 = 0.0f;

      if (mode != MODE_OFF)
      {
        cliPrintf("stop first\n");
      }
      else
      {
        for (int i=0; i<100; i++)
        {
          float v = safetyGetPitch();

          sum  += v;
          sum2 += v * v;
          k_msleep(10);
        }
        float mean = sum / 100.0f;
        float sd   = sqrtf(fmaxf(sum2 / 100.0f - mean * mean, 0.0f));
        char  b1[16], b2[16];

        if (mean < -20.0f || mean > 20.0f)
        {
          cliPrintf("cal %s deg out of range (-20 ~ 20), not set\n", fmtF(b1, sizeof(b1), mean, 1));
        }
        else
        {
          pitch_offset = mean * DEG_TO_RAD;
          cliPrintf("cal mean %s deg, sd %s deg (1 s)\n", fmtF(b1, sizeof(b1), mean, 2), fmtF(b2, sizeof(b2), sd, 2));
        }
      }
    }
    else if (args->argc == 2)
    {
      float deg = args->getFloat(1);

      if (mode != MODE_OFF)
      {
        cliPrintf("stop first\n");
      }
      else if (deg < -20.0f || deg > 20.0f)
      {
        cliPrintf("offset -20 ~ 20 deg\n");
      }
      else
      {
        pitch_offset = deg * DEG_TO_RAD;
      }
    }
    cliPrintf("pitch offset %s deg\n", fmtF(b, sizeof(b), pitch_offset * RAD_TO_DEG, 1));
    ret = true;
  }

  // policy vhold [on|off | gain <kp> <ki> | vmax <m/s>] : 바깥 속도 PI 루프 (sel 5). cmd 가 목표 속도가 된다
  if (args->argc >= 1 && args->argc <= 4 && args->isStr(0, "vhold") == true)
  {
    bool  bad = false;
    char  b1[16], b2[16], b3[16], b4[16], b5[16];

    if (args->argc == 2 && args->isStr(1, "on") == true)
    {
      if (mode != MODE_OFF) bad = true; else vhold_on = true;
    }
    else if (args->argc == 2 && args->isStr(1, "off") == true)
    {
      if (mode != MODE_OFF) bad = true; else vhold_on = false;
    }
    else if (args->argc == 4 && args->isStr(1, "gain") == true)
    {
      float kp = args->getFloat(2);
      float ki = args->getFloat(3);

      if (mode != MODE_OFF || kp < 0.0f || kp > 5.0f || ki < 0.0f || ki > 6.0f) bad = true;
      else { vhold_kp = kp; vhold_ki = ki; }
    }
    else if (args->argc == 3 && args->isStr(1, "vmax") == true)
    {
      float vm = args->getFloat(2);

      if (mode != MODE_OFF || vm < 0.01f || vm > 0.15f) bad = true;
      else vhold_vmax = vm;
    }
    else if (args->argc != 1)
    {
      bad = true;
    }
    if (bad) cliPrintf("stop first / kp 0~5, ki 0~6, vmax 0.01~0.15 m/s\n");
    cliPrintf("vhold %s, kp %s ki %s, vmax %s m/s (cmd 1), out %s, v %s m/s\n", vhold_on ? "on" : "off",
              fmtF(b1, sizeof(b1), vhold_kp, 2), fmtF(b2, sizeof(b2), vhold_ki, 2), fmtF(b3, sizeof(b3), vhold_vmax, 3),
              fmtF(b4, sizeof(b4), vhold_out, 2), fmtF(b5, sizeof(b5), vhold_v, 3));
    ret = true;
  }

  // policy azero [off | <rate deg/rad> [max deg]] : RUN 중 자동 영점 보정
  if (args->argc >= 1 && args->argc <= 3 && args->isStr(0, "azero") == true)
  {
    bool bad = false;

    if (args->argc == 2 && args->isStr(1, "off") == true)
    {
      if (mode != MODE_OFF) bad = true; else az_rate = 0.0f;
    }
    else if (args->argc >= 2)
    {
      float rate = args->getFloat(1);
      float mx   = args->argc == 3 ? args->getFloat(2) : az_max;

      if (mode != MODE_OFF || rate < 0.0f || rate > 5.0f || mx <= 0.0f || mx > 15.0f) bad = true;
      else { az_rate = rate; az_max = mx; }
    }
    if (bad) cliPrintf("stop first / azero off | azero <rate 0~5 deg/rad> [max 0~15 deg]\n");
    printAzero();
    ret = true;
  }

  // policy est [comp|kalman | q <q_angle> <q_bias> <r>] : pitch 추정 방법 (단위 deg², TKJ 기본 0.001 0.003 0.03)
  if (args->argc >= 1 && args->argc <= 5 && args->isStr(0, "est") == true)
  {
    bool          bad = false;
    policy_snap_t s;

    if (args->argc == 2 && args->isStr(1, "comp") == true)
    {
      if (mode != MODE_OFF) bad = true; else est_mode = EST_COMP;
    }
    else if (args->argc == 2 && args->isStr(1, "kalman") == true)
    {
      if (mode != MODE_OFF) bad = true; else est_mode = EST_KALMAN;
    }
    else if (args->argc == 5 && args->isStr(1, "q") == true)
    {
      float qa = args->getFloat(2);
      float qb = args->getFloat(3);
      float r  = args->getFloat(4);

      if (mode != MODE_OFF || qa <= 0.0f || qb <= 0.0f || r <= 0.0f || qa > 10.0f || qb > 10.0f || r > 100.0f) bad = true;
      else { kf_qa_deg = qa; kf_qb_deg = qb; kf_r_deg = r; }
    }
    else if (args->argc != 1)
    {
      bad = true;
    }
    if (bad) cliPrintf("stop first / est comp|kalman | est q <q_angle> <q_bias> <r> (deg^2, > 0)\n");
    getSnap(&s);
    printEst(&s);
    ret = true;
  }

  // policy pid [on|off | gain <kp> <ki> <kd> | wheel <kx> <kv> | imax <ctrl>] : 정책 대신 PID (Issue #13)
  if (args->argc >= 1 && args->argc <= 5 && args->isStr(0, "pid") == true)
  {
    bool bad = false;

    if (args->argc == 2 && args->isStr(1, "on") == true)
    {
      if (mode != MODE_OFF) bad = true; else pid_on = true;
    }
    else if (args->argc == 2 && args->isStr(1, "off") == true)
    {
      if (mode != MODE_OFF) bad = true; else pid_on = false;
    }
    else if (args->argc == 5 && args->isStr(1, "gain") == true)
    {
      float kp = args->getFloat(2);
      float ki = args->getFloat(3);
      float kd = args->getFloat(4);

      if (mode != MODE_OFF || kp < 0.0f || kp > 200.0f || ki < 0.0f || ki > 200.0f || kd < 0.0f || kd > 20.0f) bad = true;
      else { pid_kp = kp; pid_ki = ki; pid_kd = kd; }
    }
    else if (args->argc == 4 && args->isStr(1, "wheel") == true)
    {
      float kx = args->getFloat(2);
      float kv = args->getFloat(3);

      if (mode != MODE_OFF || kx < -1.0f || kx > 1.0f || kv < -1.0f || kv > 1.0f) bad = true;
      else { pid_kx = kx; pid_kv = kv; }
    }
    else if (args->argc == 3 && args->isStr(1, "imax") == true)
    {
      float im = args->getFloat(2);

      if (mode != MODE_OFF || im < 0.0f || im > 1.0f) bad = true;
      else pid_imax = im;
    }
    else if (args->argc != 1)
    {
      bad = true;
    }
    if (bad) cliPrintf("stop first / kp 0~200, ki 0~200, kd 0~20, kx kv -1~1, imax 0~1\n");
    printPid();
    ret = true;
  }

  // policy fdump : 마지막 RUN 의 마지막 2 s 를 매 step(5 ms) 로 (진동 계측)
  if (args->argc == 1 && args->isStr(0, "fdump") == true)
  {
    uint32_t n     = fast_cnt < POLICY_FAST_MAX ? fast_cnt : POLICY_FAST_MAX;
    uint32_t first = fast_cnt - n;

    cliPrintf("fast %u steps (5 ms), mode %s\n", (unsigned)n, mode_str[mode]);
    cliPrintf("%s %s %s %s %s %s %s %s\n", "i", "pitch_mrad", "rate_mrad", "act_l", "act_r", "vel_l", "vel_r", "dt_l dt_r");
    for (uint32_t i=first; i<fast_cnt; i++)
    {
      policy_fast_t *f = &fast_buf[i % POLICY_FAST_MAX];

      cliPrintf("%u %d %d %d %d %d %d %d %d\n", (unsigned)(i - first), f->pitch_mrad, f->rate_mrad, f->act_x1000[0], f->act_x1000[1],
                f->vel_x100[0], f->vel_x100[1], f->dtick[0], f->dtick[1]);
      if ((i % 20) == 19) k_msleep(1);
    }
    cliPrintf("end\n");
    ret = true;
  }

  // policy mtest step|ramp <duty%> : 모터 응답 측정 (바퀴를 든 채). 두 모터에 계단 또는 1.4 s 선형 증가 duty 를 주고
  // 2 ms 마다 엔코더 틱을 기록해 출력. 0.1 s 쉰 뒤 시작 (세션 28 시스템 식별)
  if (args->argc == 3 && args->isStr(0, "mtest") == true)
  {
    bool     ramp = args->isStr(1, "ramp");
    int32_t  pct  = args->getData(2);

    if (mode != MODE_OFF || (!ramp && !args->isStr(1, "step")))
    {
      cliPrintf("stop first / mtest step|ramp <duty%%>\n");
    }
    else if (pct < -60 || pct > 60)
    {
      cliPrintf("duty -60 ~ 60 %%\n");
    }
    else
    {
      static struct { uint32_t t_us; int32_t ca; int32_t cb; int16_t d_x10; } mt[POLICY_MTEST_N];
      uint32_t t0 = k_cycle_get_32();
      uint32_t tact = 0;
      bool     on   = false;

      for (int i=0; i<POLICY_MTEST_N; i++)
      {
        uint32_t t = cycToUs(k_cycle_get_32() - t0);
        int32_t  d = 0;

        if (i >= 50)
        {
          if (!on) { on = true; tact = t; }
          d = ramp ? (int32_t)((int64_t)pct * 10 * (t - tact) / 1400000) : pct * 10;
          if (ramp && d * (pct < 0 ? -1 : 1) > pct * 10 * (pct < 0 ? -1 : 1)) d = pct * 10;
          motorSetX10(POLICY_MOTOR_LEFT,  d);
          motorSetX10(POLICY_MOTOR_RIGHT, d);
        }
        mt[i].t_us  = t;
        mt[i].ca    = encGetCount(POLICY_ENC_LEFT);
        mt[i].cb    = encGetCount(POLICY_ENC_RIGHT);
        mt[i].d_x10 = (int16_t)d;
        k_msleep(2);
      }
      motorStop();
      cliPrintf("mtest %s %d %% (start index 50)\n", ramp ? "ramp" : "step", (int)pct);
      for (int i=0; i<POLICY_MTEST_N; i++)
      {
        cliPrintf("%d %u %d %d %d\n", i, (unsigned)mt[i].t_us, (int)mt[i].ca, (int)mt[i].cb, (int)mt[i].d_x10);
        if ((i % 20) == 19) k_msleep(1);
      }
      cliPrintf("end\n");
    }
    ret = true;
  }

  // policy scale [duty%] : ctrl 1 일 때의 duty (실물 모터를 시뮬레이션 모터 세기에 맞춤)
  if (args->argc >= 1 && args->argc <= 2 && args->isStr(0, "scale") == true)
  {
    if (args->argc == 2)
    {
      int32_t pct = args->getData(1);

      if (mode != MODE_OFF)
      {
        cliPrintf("stop first\n");
      }
      else if (pct < 10 || pct > 60)
      {
        cliPrintf("scale 10 ~ 60 %%\n");
      }
      else
      {
        ctrl_to_duty_x10 = pct * 10;
      }
    }
    cliPrintf("ctrl scale 1 = duty %d %%\n", (int)(ctrl_to_duty_x10 / 10));
    ret = true;
  }

  // policy cmd [vel yaw] | cmd timeout <ms> : 명령 (sel 5). -1 ~ 1, vel 1 = 0.25 m/s, yaw 1 = 1.0 rad/s (+ 왼쪽)
  if (args->argc >= 1 && args->isStr(0, "cmd") == true)
  {
    if (args->argc == 3 && args->isStr(1, "timeout") == true)
    {
      int32_t ms = args->getData(2);

      cmd_timeout_ms = ms < 0 ? 0 : (uint32_t)ms;
    }
    else if (args->argc == 3)
    {
      float v = args->getFloat(1);
      float y = args->getFloat(2);

      cmd_vel     = clampf(v, -1.0f, 1.0f);
      cmd_yaw     = clampf(y, -1.0f, 1.0f);
      cmd_last_ms = k_uptime_get();
    }
    printCmd();
    ret = true;
  }

  if (args->argc == 1 && args->isStr(0, "dry") == true)
  {
    cliPrintf(policyStart(MODE_DRY) ? "policy dry (motor off), %s\n" : "already running\n", modelName());
    ret = true;
  }

  if (args->argc == 1 && args->isStr(0, "start") == true)
  {
    if (safetyIsTrip())
    {
      cliPrintf("safety trip, `safety reset` first\n");
    }
    else
    {
      cliPrintf(policyStart(MODE_RUN) ? "policy RUN, %s\n" : "already running\n", modelName());
    }
    ret = true;
  }

  if (args->argc == 1 && args->isStr(0, "stop") == true)
  {
    if (mode != MODE_OFF) policyStop("cli");
    cliPrintf("policy stop\n");
    ret = true;
  }

  // policy dump : 마지막 RUN 기록 (50 ms 간격, 최대 60 s). 버튼으로 USB 없이 돌린 뒤 읽는다
  if (args->argc == 1 && args->isStr(0, "dump") == true)
  {
    uint32_t n     = log_cnt < POLICY_LOG_MAX ? log_cnt : POLICY_LOG_MAX;
    uint32_t first = log_cnt - n;
    char     b[10][16];

    cliPrintf("log %u (of %u), model %s, last stop %s\n", (unsigned)n, (unsigned)log_cnt, modelName(), stop_reason);
    if (pid_on) printPid();
    {
      char b[16];

      cliPrintf("offset %s deg, scale %d %%, vel %s, est %s\n", fmtF(b, sizeof(b), pitch_offset * RAD_TO_DEG, 1),
                (int)(ctrl_to_duty_x10 / 10), vel_str[vel_mode], est_str[est_mode]);
      printAzero();
    }
    cliPrintf("%8s %8s %8s %6s %6s %6s %6s %6s %6s %6s %6s\n", "ms", "pitch", "rate", "vel_l", "vel_r", "raw_l", "raw_r", "duty_l", "duty_r", "cmd_v", "cmd_y");
    for (uint32_t i=first; i<log_cnt; i++)
    {
      policy_log_t *p = &log_buf[i % POLICY_LOG_MAX];

      cliPrintf("%8u %8s %8s %6s %6s %6s %6s %6s %6s %6s %6s\n",
                (unsigned)(i * POLICY_LOG_DIV * POLICY_PERIOD_MS),
                fmtF(b[0], 16, p->pitch_mrad / 1000.0f, 3),
                fmtF(b[1], 16, p->rate_mrad / 1000.0f, 3),
                fmtF(b[2], 16, p->vel_x100[0] / 100.0f, 2),
                fmtF(b[3], 16, p->vel_x100[1] / 100.0f, 2),
                fmtF(b[4], 16, p->raw_x100[0] / 100.0f, 2),
                fmtF(b[5], 16, p->raw_x100[1] / 100.0f, 2),
                fmtF(b[6], 16, p->duty_x10[0] / 10.0f, 1),
                fmtF(b[7], 16, p->duty_x10[1] / 10.0f, 1),
                fmtF(b[8], 16, p->cmd_x100[0] / 100.0f, 2),
                fmtF(b[9], 16, p->cmd_x100[1] / 100.0f, 2));
    }
    cliPrintf("end\n");
    ret = true;
  }

  // policy watch time_ms [interval_ms] : 실행 중 관측·행동을 주기적으로 찍는다 (cli 를 그동안 막음)
  if (args->argc >= 2 && args->isStr(0, "watch") == true)
  {
    uint32_t time_ms  = (uint32_t)args->getData(1);
    uint32_t interval = args->argc >= 3 ? (uint32_t)args->getData(2) : 100;
    int64_t  end      = k_uptime_get() + time_ms;

    if (interval < 10) interval = 10;
    printSnapHeader();
    while (k_uptime_get() < end)
    {
      policy_snap_t s;

      getSnap(&s);
      printSnap(&s);
      if (mode == MODE_OFF) break;
      k_msleep(interval);
    }
    cliPrintf("mode %s, last stop %s, overrun %u\n", mode_str[mode], stop_reason, (unsigned)stat.overrun);
    ret = true;
  }


  if (ret != true)
  {
    cliPrintf("policy info\n");
    cliPrintf("policy test [repeat]\n");
    cliPrintf("policy sel 1|2|3|4|5 (3 = Part 4 DR phase 7, 4 = DR + position penalty, 5 = Part 5 cmd)\n");
    cliPrintf("policy cmd [vel yaw] (-1~1, sel 5) | cmd timeout <ms> (0 = off)\n");
    cliPrintf("policy vel raw|avg [n]|zero\n");
    cliPrintf("policy offset [deg | cal] (cal = 1 s average while held at the balance point)\n");
    cliPrintf("policy azero [off | <rate deg/rad> [max deg]] (auto zero during RUN)\n");
    cliPrintf("policy est [comp|kalman | q <q_angle> <q_bias> <r>] (pitch estimator, deg^2)\n");
    cliPrintf("policy pid [on|off | gain <kp> <ki> <kd> | wheel <kx> <kv> | imax <ctrl>] (classic control instead of the policy)\n");
    cliPrintf("policy vhold [on|off | gain <kp> <ki> | vmax <m/s>] (sel 5, cmd = target speed)\n");
    cliPrintf("policy scale [duty%%]\n");
    cliPrintf("policy dry|start|stop\n");
    cliPrintf("policy watch time_ms [interval_ms]\n");
    cliPrintf("policy mtest step|ramp <duty%%> (motor response, wheels lifted)\n");
    cliPrintf("policy dump | fdump (last 2 s, every 5 ms step)\n");
    cliPrintf("SW1 / ext button (P1.09) : start (after 2 s) / stop, LED (P2.09) on = run\n");
  }
}

#endif


MODULE_DEF(policy){
  .name     = "policy",
  .priority = MODULE_PRI_NORMAL,
  .init     = policyInit,
};

#endif
