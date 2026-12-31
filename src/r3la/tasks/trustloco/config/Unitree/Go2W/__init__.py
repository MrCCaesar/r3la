import gymnasium as gym

gym.register(
    id="R3la-TrustLoco-Go2W",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.parkour_env_cfg:Go2WEnvCfg",
        "rsl_rl_cfg_entry_point": f"{__name__}.agents.rsl_rl_ppo_cfg:Go2WRunnerCfg",
        "default_agent": "rsl_rl",
    },
)
