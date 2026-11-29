using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Session-local emotional memory. Values persist across individual animation
    /// responses, but intentionally reset when the demo closes.
    /// </summary>
    public sealed class PetEmotionModel : MonoBehaviour
    {
        [Header("Gentle-curious personality")]
        [Range(0f, 1f)] public float friendliness = .82f;
        [Range(0f, 1f)] public float playfulness = .56f;
        [Range(0f, 1f)] public float calmness = .72f;
        [Range(0f, 1f)] public float sensitivity = .42f;
        [Range(0f, 1f)] public float independence = .48f;

        [Header("Persistent session state")]
        [Range(0f, 1f)] public float energy = .72f;
        [Range(0f, 1f)] public float excitement = .30f;
        [Range(0f, 1f)] public float attention = .46f;
        [Range(0f, 1f)] public float affinity = .55f;
        [Range(0f, 1f)] public float curiosity = .62f;
        [Range(0f, 1f)] public float disturbance = .06f;

        public bool IsSleeping { get; private set; }
        public bool PersonPresent { get; private set; } = true;

        public string MoodLabel
        {
            get
            {
                if (IsSleeping) return disturbance > .45f ? "浅睡、被打扰" : "安稳睡眠";
                if (disturbance > .7f) return "需要一点空间";
                if (energy < .2f) return "疲倦";
                if (excitement > .72f) return "兴奋、想玩";
                if (attention > .72f) return "专注观察";
                if (affinity > .72f) return "亲近放松";
                return curiosity > .6f ? "温和好奇" : "平静陪伴";
            }
        }

        public float WelcomeStrength => Mathf.Clamp01(.35f + affinity * .4f + excitement * .2f - disturbance * .25f);
        public float TailActivity => Mathf.Clamp01(.12f + excitement * .65f + curiosity * .2f - disturbance * .1f);
        public float AmbientActivity => Mathf.Clamp01(.18f + energy * .42f + curiosity * .2f);

        private void Update()
        {
            float dt = Time.deltaTime;
            energy = Mathf.Clamp01(energy + (IsSleeping ? .012f : -.0008f) * dt);
            excitement = Mathf.MoveTowards(excitement, PersonPresent ? .26f : .12f,
                dt * Mathf.Lerp(.018f, .045f, calmness));
            attention = Mathf.MoveTowards(attention, PersonPresent ? .40f : .18f, dt * .025f);
            curiosity = Mathf.MoveTowards(curiosity, .56f, dt * .008f);
            disturbance = Mathf.MoveTowards(disturbance, 0f, dt * Mathf.Lerp(.012f, .035f, calmness));
        }

        public void Register(PetExperienceDemo.InteractionEvent interaction)
        {
            switch (interaction)
            {
                case PetExperienceDemo.InteractionEvent.Approach:
                    PersonPresent = true;
                    IsSleeping = false;
                    attention += .32f;
                    excitement += .12f * friendliness;
                    affinity += .018f;
                    curiosity += .08f;
                    break;
                case PetExperienceDemo.InteractionEvent.Leave:
                    PersonPresent = false;
                    attention -= .12f;
                    excitement -= .08f;
                    break;
                case PetExperienceDemo.InteractionEvent.CallName:
                    attention += .34f;
                    curiosity += .08f;
                    disturbance += IsSleeping ? .12f * sensitivity : 0f;
                    break;
                case PetExperienceDemo.InteractionEvent.SuddenSound:
                    attention += .45f;
                    excitement += .18f;
                    disturbance += .22f * sensitivity;
                    break;
                case PetExperienceDemo.InteractionEvent.ShortTouch:
                case PetExperienceDemo.InteractionEvent.LongTouch:
                    affinity += .035f * friendliness;
                    excitement -= .04f * calmness;
                    disturbance += IsSleeping ? .08f : 0f;
                    break;
                case PetExperienceDemo.InteractionEvent.DoubleTouch:
                    affinity += .02f;
                    excitement += .13f * playfulness;
                    disturbance += IsSleeping ? .16f : 0f;
                    break;
                case PetExperienceDemo.InteractionEvent.RepeatedTouch:
                    excitement += .18f * playfulness;
                    disturbance += IsSleeping ? .28f : .10f * sensitivity;
                    break;
                case PetExperienceDemo.InteractionEvent.Wave:
                case PetExperienceDemo.InteractionEvent.Beckon:
                    attention += .22f;
                    curiosity += .08f;
                    excitement += .06f;
                    break;
                case PetExperienceDemo.InteractionEvent.Sleep:
                case PetExperienceDemo.InteractionEvent.TiredToSleep:
                    IsSleeping = true;
                    excitement -= .22f;
                    attention -= .20f;
                    break;
                case PetExperienceDemo.InteractionEvent.Wake:
                    IsSleeping = false;
                    energy += .22f;
                    attention += .20f;
                    break;
                case PetExperienceDemo.InteractionEvent.SitObserve:
                    attention += .10f;
                    curiosity += .05f;
                    excitement -= .03f;
                    break;
                case PetExperienceDemo.InteractionEvent.SitRelaxed:
                case PetExperienceDemo.InteractionEvent.LieAwake:
                case PetExperienceDemo.InteractionEvent.SideRest:
                    excitement -= .08f;
                    disturbance -= .04f;
                    energy += .015f;
                    break;
                case PetExperienceDemo.InteractionEvent.SitToSleep:
                    IsSleeping = true;
                    excitement -= .16f;
                    attention -= .12f;
                    break;
                case PetExperienceDemo.InteractionEvent.SleepToLie:
                case PetExperienceDemo.InteractionEvent.LieToSit:
                    IsSleeping = false;
                    attention += .08f;
                    break;
                case PetExperienceDemo.InteractionEvent.WalkBack:
                case PetExperienceDemo.InteractionEvent.SlowCurveLeft:
                case PetExperienceDemo.InteractionEvent.SlowCurveRight:
                case PetExperienceDemo.InteractionEvent.WalkCurveLeft:
                case PetExperienceDemo.InteractionEvent.WalkCurveRight:
                case PetExperienceDemo.InteractionEvent.TrotLeft:
                case PetExperienceDemo.InteractionEvent.TrotRight:
                case PetExperienceDemo.InteractionEvent.RunLeft:
                case PetExperienceDemo.InteractionEvent.RunRight:
                case PetExperienceDemo.InteractionEvent.SneakLeft:
                case PetExperienceDemo.InteractionEvent.SneakRight:
                case PetExperienceDemo.InteractionEvent.Sprint:
                case PetExperienceDemo.InteractionEvent.SprintLeft:
                case PetExperienceDemo.InteractionEvent.SprintRight:
                    energy -= .025f;
                    attention += .04f;
                    break;
                case PetExperienceDemo.InteractionEvent.JumpUp:
                case PetExperienceDemo.InteractionEvent.JumpDown:
                case PetExperienceDemo.InteractionEvent.RunningJump:
                case PetExperienceDemo.InteractionEvent.TrottingJump:
                case PetExperienceDemo.InteractionEvent.LongJump:
                    energy -= .045f;
                    excitement += .08f;
                    break;
                case PetExperienceDemo.InteractionEvent.Eat:
                case PetExperienceDemo.InteractionEvent.EatAlternate:
                case PetExperienceDemo.InteractionEvent.StandEatOne:
                case PetExperienceDemo.InteractionEvent.StandEatTwo:
                    energy += .035f;
                    excitement -= .025f;
                    break;
                case PetExperienceDemo.InteractionEvent.Drink:
                case PetExperienceDemo.InteractionEvent.StandDrink:
                    energy += .015f;
                    disturbance -= .02f;
                    break;
                case PetExperienceDemo.InteractionEvent.Urinate:
                    energy -= .015f;
                    disturbance -= .04f;
                    break;
                case PetExperienceDemo.InteractionEvent.LickMuzzle:
                case PetExperienceDemo.InteractionEvent.LickPaw:
                case PetExperienceDemo.InteractionEvent.ShakeFur:
                case PetExperienceDemo.InteractionEvent.Yawn:
                    excitement -= .03f;
                    energy -= .015f;
                    break;
                case PetExperienceDemo.InteractionEvent.WelcomeHome:
                    PersonPresent = true;
                    IsSleeping = false;
                    excitement += .30f * friendliness;
                    attention += .36f;
                    affinity += .025f;
                    break;
            }

            energy = Mathf.Clamp01(energy);
            excitement = Mathf.Clamp01(excitement);
            attention = Mathf.Clamp01(attention);
            affinity = Mathf.Clamp01(affinity);
            curiosity = Mathf.Clamp01(curiosity);
            disturbance = Mathf.Clamp01(disturbance);
        }

        public void Synchronize(bool sleeping, bool present)
        { IsSleeping = sleeping; PersonPresent = present; }

        public void ResetSession()
        {
            energy = .72f;
            excitement = .30f;
            attention = .46f;
            affinity = .55f;
            curiosity = .62f;
            disturbance = .06f;
            IsSleeping = false;
            PersonPresent = true;
        }
    }
}
