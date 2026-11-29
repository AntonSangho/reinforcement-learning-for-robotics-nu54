#ifndef POLICY_ACTOR_H_
#define POLICY_ACTOR_H_

// 두 단계 정책의 forward 함수. 생성된 actor.h 는 같은 이름의 static 배열을 쓰므로
// 각각 다른 .c 파일에 넣고 이 함수로만 부른다.

#define POLICY_OBS_SIZE     4
#define POLICY_ACTION_SIZE  2

void actorPhase1Forward(const float *obs, float *action);
void actorPhase2Forward(const float *obs, float *action);
void actorDrForward(const float *obs, float *action);       // Part 4 도메인 랜덤화 (sel 3, 은닉 32)
void actorDr2Forward(const float *obs, float *action);      // Part 4 DR + 오프셋 ±0.15 + 위치 벌점 (sel 4, 은닉 32)

#define POLICY_MODEL_MAX    4

#endif
