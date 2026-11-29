#ifndef POLICY_ACTOR_H_
#define POLICY_ACTOR_H_

// 단계별 정책의 forward 함수. 생성된 actor.h 는 같은 이름의 static 배열을 쓰므로
// 각각 다른 .c 파일에 넣고 이 함수로만 부른다.
//
// 관측 배열은 6개 [pitch, rate, vel_l, vel_r, cmd_vel, cmd_yaw].
// sel 1~4 (관측 4개) 는 앞의 4개만 읽고, sel 5 (Part 5) 는 6개를 모두 읽는다.

#define POLICY_OBS_SIZE     6
#define POLICY_ACTION_SIZE  2

void actorPhase1Forward(const float *obs, float *action);
void actorPhase2Forward(const float *obs, float *action);
void actorDrForward(const float *obs, float *action);       // Part 4 도메인 랜덤화 (sel 3, 은닉 32)
void actorDr2Forward(const float *obs, float *action);      // Part 4 DR + 오프셋 ±0.15 + 위치 벌점 (sel 4, 은닉 32)
void actorCmdForward(const float *obs, float *action);      // Part 5 명령 조건 10단계 (sel 5, 은닉 48, 관측 6)

#define POLICY_MODEL_MAX    5
#define POLICY_MODEL_CMD    5       // 명령(cmd_vel, cmd_yaw)을 관측으로 받는 정책

#endif
