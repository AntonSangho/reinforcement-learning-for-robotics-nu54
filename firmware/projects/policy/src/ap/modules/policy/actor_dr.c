/* actor_dr.c — Part 4 도메인 랜덤화 정책 (best_model, 은닉 32). actor.h 의 static 가중치를 이 파일 안에 가둔다 */

#include "actor_dr.h"
#include "policy_actor.h"


void actorDrForward(const float *obs, float *action)
{
  actor_forward(obs, action);
}
