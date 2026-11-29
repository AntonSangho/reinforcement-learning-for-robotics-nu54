/* actor_cmd.c — Part 5 명령 조건 정책 (10단계 best_model, 은닉 48, 관측 6개). actor.h 의 static 가중치를 이 파일 안에 가둔다 */

#include "actor_cmd.h"
#include "policy_actor.h"


void actorCmdForward(const float *obs, float *action)
{
  actor_forward(obs, action);
}
