# Go2-W 资产清单

来源为 TrustLoco 4577e8b，URDF 的 SHA256 为 916a0c7cedcee86a2f8eebd435242d3c9bd4af40272bcb73b18ff57a7d836bf9

采用 Isaac Lab 3.1 URDF 导入器，合并固定关节，禁用关节驱动。下表为合并前 SI 单位。深度光心相对基座 (0.31, 0, 0.09) m，俯角 8–12°，水平视场 87°。

| 连杆 | kg | 惯量 xx yy zz xy xz yz | 碰撞体 |
|---|---|---|---|
| base | 6.921 | 0.02448 0.098077 0.107 0.00012166 0.0014849 -3.12E-05 | box, box |
| Head_upper | 0.001 | 9.6e-06 9.6e-06 9.6e-06 0 0 0 | cylinder |
| Head_lower | 0.001 | 9.6e-06 9.6e-06 9.6e-06 0 0 0 | — |
| cam_mount_link | 0.001 | 1e-06 1e-06 1e-06 0 0 0 | — |
| cam_body_link | 0.001 | 1e-06 1e-06 1e-06 0 0 0 | — |
| FL_hip | 0.678 | 0.00048 0.000884 0.000596 -3.01E-06 1.11E-06 -1.42E-06 | cylinder |
| FL_thigh | 1.152 | 0.00584 0.0058 0.00103 8.72E-05 -0.000289 0.000808 | box |
| FL_calf | 0.154 | 0.00108 0.0011 3.29E-05 3.4E-07 1.72E-05 8.28E-06 | cylinder |
| FL_calflower | — | — | cylinder |
| FL_calflower1 | — | — | cylinder |
| FL_foot_motor | 0.646 | 0.001 0.0016 0.001 0 0 0 | cylinder |
| FL_foot | 0.520 | 0.0007 0.0012 0.0007 0 0 0 | cylinder |
| FR_hip | 0.678 | 0.00048 0.000884 0.000596 3.01E-06 1.11E-06 1.42E-06 | cylinder |
| FR_thigh | 1.152 | 0.00584 0.0058 0.00103 -8.72E-05 -0.000289 -0.000808 | box |
| FR_calf | 0.154 | 0.00108 0.0011 3.29E-05 -3.4E-07 1.72E-05 -8.28E-06 | cylinder |
| FR_calflower | — | — | cylinder |
| FR_calflower1 | — | — | cylinder |
| FR_foot_motor | 0.646 | 0.001 0.0016 0.001 0 0 0 | cylinder |
| FR_foot | 0.520 | 0.0007 0.0012 0.0007 0 0 0 | cylinder |
| RL_hip | 0.678 | 0.00048 0.000884 0.000596 3.01E-06 -1.11E-06 -1.42E-06 | cylinder |
| RL_thigh | 1.152 | 0.00584 0.0058 0.00103 8.72E-05 -0.000289 0.000808 | box |
| RL_calf | 0.154 | 0.00108 0.0011 3.29E-05 3.4E-07 1.72E-05 8.28E-06 | cylinder |
| RL_calflower | — | — | cylinder |
| RL_calflower1 | — | — | cylinder |
| RL_foot_motor | 0.646 | 0.001 0.0016 0.001 0 0 0 | cylinder |
| RL_foot | 0.520 | 0.0007 0.0012 0.0007 0 0 0 | cylinder |
| RR_hip | 0.678 | 0.00048 0.000884 0.000596 -3.01E-06 -1.11E-06 1.42E-06 | cylinder |
| RR_thigh | 1.152 | 0.00584 0.0058 0.00103 -8.72E-05 -0.000289 -0.000808 | box |
| RR_calf | 0.154 | 0.00108 0.0011 3.29E-05 -3.4E-07 1.72E-05 -8.28E-06 | cylinder |
| RR_calflower | — | — | cylinder |
| RR_calflower1 | — | — | cylinder |
| RR_foot_motor | 0.646 | 0.001 0.0016 0.001 0 0 0 | cylinder |
| RR_foot | 0.520 | 0.0007 0.0012 0.0007 0 0 0 | cylinder |
| imu | 0 | 0 0 0 0 0 0 | — |

| 关节 | 轴 | 力矩 | 速度 |
|---|---|---|---|
| FL_hip_joint | 1 0 0 | 23.7 | 30.1 |
| FL_thigh_joint | 0 1 0 | 23.7 | 30.1 |
| FL_calf_joint | 0 1 0 | 35.55 | 20.07 |
| FL_foot_joint | 0 1 0 | 23.7 | 30.1 |
| FR_hip_joint | 1 0 0 | 23.7 | 30.1 |
| FR_thigh_joint | 0 1 0 | 23.7 | 30.1 |
| FR_calf_joint | 0 1 0 | 35.55 | 20.07 |
| FR_foot_joint | 0 1 0 | 23.7 | 30.1 |
| RL_hip_joint | 1 0 0 | 23.7 | 30.1 |
| RL_thigh_joint | 0 1 0 | 23.7 | 30.1 |
| RL_calf_joint | 0 1 0 | 35.55 | 20.07 |
| RL_foot_joint | 0 1 0 | 23.7 | 30.1 |
| RR_hip_joint | 1 0 0 | 23.7 | 30.1 |
| RR_thigh_joint | 0 1 0 | 23.7 | 30.1 |
| RR_calf_joint | 0 1 0 | 35.55 | 20.07 |
| RR_foot_joint | 0 1 0 | 23.7 | 30.1 |
