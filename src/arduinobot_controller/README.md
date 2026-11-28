# arduinobot_controller

ros2_control configuration for **Arduinobot**: which controllers run, which joints they control, and a launch file that starts them.

In simulation, the controllers run inside Gazebo's controller manager, which the `gz_ros2_control` plugin in [`arduinobot_description`](../arduinobot_description/README.md) provides. This package only tells it **what** to run.

## Contents

```
arduinobot_controller/
├── config/arduinobot_controllers.yaml   # controller types, joints and settings
└── launch/controller.launch.py          # spawns the three controllers
```

## Controllers

| Controller | Type | Joints | Interface | What it does |
|---|---|---|---|---|
| `joint_state_broadcaster` | `joint_state_broadcaster/JointStateBroadcaster` | all | position (state) | Publishes every joint's position on `/joint_states` |
| `arm_controller` | `joint_trajectory_controller/JointTrajectoryController` | `joint_1`, `joint_2`, `joint_3` | position | Moves the arm smoothly along a trajectory |
| `gripper_controller` | `forward_command_controller/ForwardCommandController` | `joint_4`, `joint_5` | position | Sends finger positions straight to the joints |

The controller manager runs at `update_rate: 10` Hz.

### `arm_controller` settings

| Setting | Value | Meaning |
|---|---|---|
| `open_loop_control` | `true` | Starts each new trajectory from the **last commanded** position, not the measured one. Suits hobby servos, which can't report their real position |
| `allow_integration_in_goal_trajectories` | `true` | Accepts trajectories that give only velocities (or accelerations) and works out the positions itself |

### Why the gripper controls two joints

The left finger (`joint_5`) was originally a **mimic** of the right finger (`joint_4`) in the URDF. On ROS 2 Jazzy with Gazebo Harmonic, that left the gripper stuck in simulation, so both fingers are now commanded directly, with mirrored values. Details: [troubleshooting guide, entry 13](../../docs/troubleshooting-gazebo-ros2-control.md#13-the-arm-moves-but-the-gripper-is-stuck).

## Usage

Start Gazebo first, then spawn the controllers **once**:

```bash
# Terminal 1
ros2 launch arduinobot_description gazebo.launch.py

# Terminal 2, once the robot appears in Gazebo
ros2 launch arduinobot_controller controller.launch.py
```

Each spawner prints `Configured and activated <controller>` and then exits. The terminal returning to the prompt is expected: the controllers keep running inside Gazebo.

```bash
ros2 control list_controllers    # all three should be "active"
```

### Move the arm

```bash
ros2 topic pub --once /arm_controller/joint_trajectory trajectory_msgs/msg/JointTrajectory "{
  joint_names: [joint_1, joint_2, joint_3],
  points: [{positions: [0.5, 0.3, -0.4], time_from_start: {sec: 2}}]
}"
```
Limits: each arm joint goes from −π/2 to π/2 (about −1.57 to 1.57 rad).

### Move the gripper

Two values, one per finger, mirrored: `joint_4` goes from −π/2 to 0, and `joint_5` from 0 to π/2.

```bash
ros2 topic pub --once /gripper_controller/commands std_msgs/msg/Float64MultiArray "{data: [-0.7, 0.7]}"
ros2 topic pub --once /gripper_controller/commands std_msgs/msg/Float64MultiArray "{data: [0.0, 0.0]}"
```

### Watch the joints

```bash
ros2 topic echo /joint_states --field position    # order: joint_1 … joint_5
```

## About `controller.launch.py`

The file also defines a `robot_state_publisher` and a `ros2_control_node`, but **doesn't launch them**. Only the three spawners are in the returned `LaunchDescription`. In simulation Gazebo already provides both, and starting them as well makes the spawners hang ([entry 9](../../docs/troubleshooting-gazebo-ros2-control.md#9-spawners-wait-forever)). They're kept for later, for the real robot, where there's no Gazebo and `ros2_control_node` is needed.

## If something goes wrong

See the [troubleshooting guide](../../docs/troubleshooting-gazebo-ros2-control.md). The most common problems:

- **`Controller already loaded` / `Failed to configure`:** an old Gazebo is still running. Run `pkill -f "gz sim"` and start again.
- **Gazebo crashes when the robot spawns:** check the YAML for `ros__parameters`, with two underscores.
- **A command seems ignored:** the gripper needs exactly two values, and it may help to move the arm first.
