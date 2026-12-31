from isaaclab.utils import configclass

from isaaclab_rl.rsl_rl import RslRlMLPModelCfg, RslRlOnPolicyRunnerCfg, RslRlPpoAlgorithmCfg


@configclass
class TrustLocoPpoCfg(RslRlPpoAlgorithmCfg):
    frame_width: int = 55
    mlp_fusion: bool = False
    student_start: int = 3000
    student_end: int = 5000
    mask_start: int = 7000


@configclass
class Go2WRunnerCfg(RslRlOnPolicyRunnerCfg):
    class_name = "r3la.tasks.trustloco.runner:TrustLocoRunner"
    init_at_random_ep_len = False
    seed = 0
    num_steps_per_env = 24
    max_iterations = 50000
    save_interval = 100
    experiment_name = "trustloco_go2w"
    run_name = "ReproductionRun"
    obs_groups = {"actor": ["current"], "critic": ["current", "scan", "velocity", "priv", "history"]}
    actor = RslRlMLPModelCfg(
        class_name="rsl_rl.models.trustloco:TrustLocoActor",
        hidden_dims=[512, 256, 128],
        activation="elu",
        obs_normalization=False,
        distribution_cfg=RslRlMLPModelCfg.GaussianDistributionCfg(init_std=1.0),
    )
    critic = RslRlMLPModelCfg(hidden_dims=[512, 256, 128], activation="elu", obs_normalization=False)
    algorithm = TrustLocoPpoCfg(
        class_name="rsl_rl.algorithms.trustloco_ppo:TrustLocoPPO",
        value_loss_coef=1.0,
        use_clipped_value_loss=True,
        clip_param=0.2,
        entropy_coef=0.01,
        num_learning_epochs=5,
        num_mini_batches=4,
        learning_rate=0.0002,
        schedule="adaptive",
        gamma=0.99,
        lam=0.95,
        desired_kl=0.01,
        max_grad_norm=1.0,
    )
