# Troubleshooting: Gazebo + ros2_control on ROS 2 Jazzy

These are the problems I ran into while getting Arduinobot to simulate in **Gazebo Harmonic** with **ros2_control** on **ROS 2 Jazzy**, and how each one was fixed.

The course I'm following was recorded for **ROS 2 Humble with Ignition Gazebo**. Many of these problems come from the differences between those versions, so if you're following a Humble tutorial on Jazzy, this page may save you some time.

Each entry follows the same pattern: **symptom → cause → fix**.

---

## Contents

**Spawning the robot**
1. [`No such file or directory: .../launch/gz/sim.launch.py`](#1-no-such-file-or-directory-launchgzsimlaunchpy)
2. [Robot doesn't appear: `Must specify either -file, -param, -string or -topic`](#2-robot-doesnt-appear-must-specify-either--file--param--string-or--topic)
3. [Robot spawns but meshes are missing](#3-robot-spawns-but-meshes-are-missing)
4. [`TypeError: Failed to normalize given item of type '<class 'bool'>'`](#4-typeerror-failed-to-normalize-given-item-of-type-class-bool)

**ros2_control**

5. [The arm falls over in Gazebo](#5-the-arm-falls-over-in-gazebo)
6. [Gazebo crashes: `Sequences can only be values and not keys in params`](#6-gazebo-crashes-sequences-can-only-be-values-and-not-keys-in-params)
7. [`text not specified in the min tag`](#7-text-not-specified-in-the-min-tag)
8. [`colcon build` fails: `file INSTALL cannot find ".../("`](#8-colcon-build-fails-file-install-cannot-find-)

**Controllers**

9. [Spawners wait forever](#9-spawners-wait-forever)
10. [`Controller already loaded` / `Failed to configure controller`](#10-controller-already-loaded--failed-to-configure-controller)
11. [The controller launch returns to the prompt straight away](#11-the-controller-launch-returns-to-the-prompt-straight-away)

**The gripper**

12. [`Attempting to create a mimic constraint ... physics engine does not support mimic constraints`](#12-attempting-to-create-a-mimic-constraint--physics-engine-does-not-support-mimic-constraints)
13. [The arm moves but the gripper is stuck](#13-the-arm-moves-but-the-gripper-is-stuck)

[Log messages you can ignore](#log-messages-you-can-ignore) · [Debugging toolbox](#debugging-toolbox)

---

## Spawning the robot

### 1. `No such file or directory: .../launch/gz/sim.launch.py`

**Cause:** the launch file built the path to Gazebo's launch file as `.../launch` + `"/gz/sim.launch.py"`. The real file is called `gz_sim.launch.py`, with an underscore.

**Fix** ([`gazebo.launch.py`](../src/arduinobot_description/launch/gazebo.launch.py)):
```python
PythonLaunchDescriptionSource(
    os.path.join(get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py'))
```
Tip: `ls $(ros2 pkg prefix ros_gz_sim)/share/ros_gz_sim/launch` lists the real file names.

### 2. Robot doesn't appear: `Must specify either -file, -param, -string or -topic`

**Cause:** the spawn arguments were `["-topic ", "robot_description", "name", "arduinobot"]`. `"-topic "` has a trailing space, and `"name"` is missing its dash, so `create` didn't recognise either option.

**Fix:**
```python
arguments=["-topic", "robot_description", "-name", "arduinobot"]
```

### 3. Robot spawns but meshes are missing

**Cause:** the environment variable was called `GAZEBO_SIM_PATH`, which nothing reads. Each Gazebo generation uses a different name:

| Gazebo version | Used with | Variable |
|---|---|---|
| Gazebo Classic | ROS 1, ROS 2 Foxy/Humble | `GAZEBO_MODEL_PATH` |
| Ignition (Fortress) | ROS 2 Humble | `IGN_GAZEBO_RESOURCE_PATH` |
| **Gazebo Harmonic** | **ROS 2 Jazzy** | **`GZ_SIM_RESOURCE_PATH`** |

**Fix:** `SetEnvironmentVariable(name='GZ_SIM_RESOURCE_PATH', value=...)`. The value must be the folder **above** the package (`.../install/arduinobot_description/share`), because Gazebo resolves `package://arduinobot_description/meshes/...` by searching for a folder named `arduinobot_description` inside the paths it's given.

### 4. `TypeError: Failed to normalize given item of type '<class 'bool'>'`

**Cause:** to pass `is_ignition` to xacro, the launch file used a Python boolean:
```python
is_ignition = True if ros_distro == "humble" else False   # bool ❌
Command(['xacro ', LaunchConfiguration('model'), ' is_ignition:=', is_ignition])
```
Everything inside `Command([...])` must be a string or a launch substitution.

**Fix:** use strings:
```python
is_ignition = "True" if ros_distro == "humble" else "False"
```

---

## ros2_control

### 5. The arm falls over in Gazebo

**Symptom:** the robot spawns, then collapses under gravity. Nothing holds the joints.

**Cause:** the Gazebo ros2_control plugin never loaded. In [`arduinobot_gazebo.xacro`](../src/arduinobot_description/urdf/arduinobot_gazebo.xacro) the plugin name had a **single colon**:
```xml
name="gz_ros2_control:GazeboSimROS2ControlPlugin"    ❌
name="gz_ros2_control::GazeboSimROS2ControlPlugin"   ✅
```
Without the plugin there's no controller manager, and without active controllers the joints hang loose.

The plugin names are different on Humble and Jazzy. That's why the URDF uses the `is_ignition` argument to pick between them:

| | Humble + Ignition | Jazzy + Gazebo Harmonic |
|---|---|---|
| Gazebo plugin | `ign_ros2_control-system` / `ign_ros2_control::IgnitionROS2ControlPlugin` | `gz_ros2_control-system` / `gz_ros2_control::GazeboSimROS2ControlPlugin` |
| Hardware plugin | `ign_ros2_control/IgnitionSystem` | `gz_ros2_control/GazeboSimSystem` |

**How to check:** the Gazebo log should show `Loading controller_manager` and `Successful 'activate' of hardware 'RobotSystem'`.

### 6. Gazebo crashes: `Sequences can only be values and not keys in params`

**Symptom:** Gazebo aborts with a long stack trace mentioning `rclcpp::exceptions::RCLInvalidROSArgsError` and `Couldn't parse params file ... arduinobot_controllers.yaml`.

**Cause:** in [`arduinobot_controllers.yaml`](../src/arduinobot_controller/config/arduinobot_controllers.yaml), the parameter section was written as `ros_parameters`, with **one underscore**. ROS only recognises `ros__parameters`, with **two**. Without it, ROS treats everything below as node names, and fails when it hits a list (`- joint_1`).

**Fix:** use `ros__parameters:` in every section. Also remember YAML needs a space after each colon: `update_rate: 10`, not `update_rate:10`.

### 7. `text not specified in the min tag`

**Cause:** in [`arduinobot_ros2_control.xacro`](../src/arduinobot_description/urdf/arduinobot_ros2_control.xacro), the joint limits were written as attributes:
```xml
<param name="min" value="${-PI/2}"/>     ❌ ros2_control ignores value="..."
<param name="min">${-PI/2}</param>       ✅ value goes between the tags
```
URDF tags like `<limit lower="..."/>` use attributes, but ros2_control's `<param>` reads the **text** between the tags. The same file uses both styles, which is easy to mix up. Also note that `{-PI/2}` without the `$` isn't evaluated by xacro.

### 8. `colcon build` fails: `file INSTALL cannot find ".../("`

**Cause:** in the controller package's [`CMakeLists.txt`](../src/arduinobot_controller/CMakeLists.txt): `DIRECTORY config launch()`. CMake read `(` as a folder name. An earlier version also had `DESTINATION shate/...` instead of `share/...`, which installed the YAML where nothing could find it.

**Fix:**
```cmake
install(
  DIRECTORY config launch
  DESTINATION share/${PROJECT_NAME}
)
```

---

## Controllers

### 9. Spawners wait forever

**Symptom:** after starting `controller.launch.py`, nothing happens after `Spawning controller_manager RT thread`.

**Cause:** the controller launch file started its own `ros2_control_node` and `robot_state_publisher`. In simulation, **Gazebo already provides both**: the `gz_ros2_control` plugin runs a controller manager inside Gazebo, and `gazebo.launch.py` starts `robot_state_publisher`. The extra controller manager couldn't load the Gazebo hardware outside Gazebo, so it never became ready, and the spawners waited for it.

**Fix:** in simulation, [`controller.launch.py`](../src/arduinobot_controller/launch/controller.launch.py) launches **only the three spawners**. The `ros2_control_node` and `robot_state_publisher` definitions are kept in the file for later use on the real robot, but they aren't in the returned `LaunchDescription`.

### 10. `Controller already loaded` / `Failed to configure controller`

**Symptom:** every spawner prints `Controller already loaded, skipping load_controller`, then `Failed to configure controller`. This happened even after closing all terminals.

**Cause:** **old Gazebo servers were still running in the background.** Closing a Gazebo window or terminal doesn't always stop the `gz sim server` process. Each leftover server had its own controller manager, also named `/controller_manager`, with the controllers already active, and the spawners were talking to one of those.

**Fix:**
```bash
pgrep -af "gz sim"     # look for more than one "gz sim server"
pkill -f "gz sim"      # stop all of them
```
Always stop Gazebo with **Ctrl+C in the terminal that launched it**. Also, run the spawners **only once** per Gazebo session; running them again on the same session gives this message too, and it's harmless then.

### 11. The controller launch returns to the prompt straight away

This is **not a problem**. `ros2 launch` exits when all its processes have finished, and a spawner exits once it has started its controller (`process has finished cleanly`). The controllers keep running **inside Gazebo**; check with `ros2 control list_controllers`. Launch files that also start long-running nodes, like the official demos or a `ros2_control_node`, stay open until Ctrl+C.

---

## The gripper

### 12. `Attempting to create a mimic constraint ... physics engine does not support mimic constraints`

**Cause:** Gazebo's default physics engine, **DART**, doesn't support mimic constraints. The URDF used `<mimic joint="joint_4" multiplier="-1"/>` on `joint_5`, so that the left finger mirrors the right one.

**What I tried:** switching Gazebo to the **Bullet-Featherstone** engine, which supports mimic constraints. In [`gazebo.launch.py`](../src/arduinobot_description/launch/gazebo.launch.py), the engine is chosen from the ROS distro:
```python
physics_engine = "" if ros_distro == "humble" else "--physics-engine gz-physics-bullet-featherstone-plugin"
```
That made the error go away, but the gripper still didn't work (next entry).

### 13. The arm moves but the gripper is stuck

**Symptom:** all three controllers were `active`, the arm followed trajectories perfectly, but the gripper didn't move. `joint_4` crept towards its target extremely slowly, about 0.0000002 rad per update.

**How it was narrowed down:**

| Check | Result |
|---|---|
| `gripper_controller` active, subscribed to `/gripper_controller/commands`, owns `joint_4/position` | ✅ |
| ros2_control's internal command for `joint_4` (from `/controller_manager/introspection_data`) | `-1.0` ✅ the command arrived |
| `joint_4` position reported by Gazebo | `0.0` ❌ the joint didn't follow |
| Without `<mimic>` (and without finger collisions) | **the gripper moved** to every command ✅ |
| With `<mimic>` back, on Bullet | stuck again ❌ |
| Official demo `gz_ros2_control_demos gripper_mimic_joint_example_position` | both fingers move together ✅ |

So mimic joints **do** work on this Jazzy install (the official demo proves it), but **not with this robot model**. I haven't confirmed the exact reason. The main suspect is the placeholder inertia on the finger links (mass 0.01 kg but inertia 1.0 kg·m², physically impossible), which may upset the constraint solver. The demo uses realistic values.

**Fix used: command both fingers directly instead of using a mimic.**

1. [`arduinobot.urdf.xacro`](../src/arduinobot_description/urdf/arduinobot.urdf.xacro): no `<mimic>` on `joint_5`.
2. [`arduinobot_ros2_control.xacro`](../src/arduinobot_description/urdf/arduinobot_ros2_control.xacro): `joint_5` gets its own position command interface (0 … π/2).
3. [`arduinobot_controllers.yaml`](../src/arduinobot_controller/config/arduinobot_controllers.yaml): `gripper_controller` controls `joint_4` **and** `joint_5`.
4. Gripper commands now take **two mirrored values**:
   ```bash
   ros2 topic pub --once /gripper_controller/commands std_msgs/msg/Float64MultiArray "{data: [-0.7, 0.7]}"
   ```

This works on any physics engine, and it matches the real robot, where each finger servo gets its own command anyway. The trade-off is that in RViz (`display.launch.py`), `joint_5` has its own slider instead of following `joint_4`.

**Another observation, also unconfirmed:** in one session, the gripper didn't respond to commands until the arm had been moved once. After that it worked normally. If the gripper seems unresponsive, try moving the arm first.

---

## Log messages you can ignore

| Message | Why it's harmless |
|---|---|
| `QML ... Binding loop detected for property ...` | Gazebo GUI layout warnings |
| `libEGL warning: ... failed to create dri2 screen` | Graphics-driver message (NVIDIA); fine as long as the window renders |
| `Inertial.qml: Unable to assign [undefined] to QString` | Appears when clicking a link in Gazebo's Component Inspector; display only |
| `Could not enable FIFO RT scheduling policy` | Linux didn't give the controller manager real-time priority; doesn't matter in simulation |
| `Fixed joint ['virtual_joint'] is skipped` | Fixed joints can't be controlled |
| `Executor is not available during hardware component initialization` | Normal Jazzy warning |
| `Desired controller update period (0.1 s) is slower than the gazebo simulation period` | `update_rate: 10` works; a higher rate (e.g. 100) makes motion smoother |
| `Attempting to set physics options, but the physics engine doesn't support feature [CollisionPairMaxContacts]` | A note from Bullet-Featherstone |

**Tip:** in a long log, search for `ERROR`, `died` or `Aborted` first. That's almost always where the real problem is.

---

## Debugging toolbox

```bash
# Is more than one Gazebo running?
pgrep -af "gz sim"

# Controllers and their state
ros2 control list_controllers

# Which joints have which interfaces, and who claimed them
ros2 control list_hardware_interfaces

# Actual joint positions (order: joint_1 ... joint_5)
ros2 topic echo /joint_states --field position

# Is anyone listening on a command topic?
ros2 topic info /gripper_controller/commands

# What the final URDF looks like after xacro
xacro src/arduinobot_description/urdf/arduinobot.urdf.xacro is_ignition:=False

# Compare a source file with the installed copy (install/ is what ROS uses)
diff src/arduinobot_description/urdf/arduinobot.urdf.xacro \
     install/arduinobot_description/share/arduinobot_description/urdf/arduinobot.urdf.xacro
```

**Remember:** always edit files in `src/`, never in `install/`. `colcon build` copies `src/` into `install/` and overwrites any changes made there.
