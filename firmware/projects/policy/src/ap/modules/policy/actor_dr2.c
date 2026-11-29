/* actor_dr2.c — Part 4 DR 후속 정책 (오프셋 ±0.15 rad, 위치 벌점 키움, best_model, 은닉 32). actor.h 의 static 가중치를 이 파일 안에 가둔다 */

#include "actor_dr2.h"
#include "policy_actor.h"


void actorDr2Forward(const float *obs, float *action)
{
  actor_forward(obs, action);
}
