# arduinobot_msgs

Custom **interfaces** (message and service definitions) for Arduinobot. Other packages, such as [`arduinobot_py_examples`](../arduinobot_py_examples/README.md), depend on this package to use them.

## Contents

```
arduinobot_msgs/
├── srv/AddTwoints.srv   # service: add two integers
├── CMakeLists.txt       # generates the code from the .srv files
└── package.xml
```

## Interfaces

### `AddTwoints.srv`

```
#Request
int64 a
int64 b
---
#Response
int64 sum
```

A service file has two parts separated by `---`: the **request** the client sends, and the **response** the server sends back.

Note the spelling: the type is `AddTwoints`, with a lowercase `i`, because the generated name comes from the file name. Use exactly that spelling in imports and commands.

```bash
ros2 interface show arduinobot_msgs/srv/AddTwoints
```

## How it works

A `.srv` file is only a **description** of the data. During `colcon build`, `rosidl_generate_interfaces` reads it and **generates matching Python and C++ code**, so nodes can simply do:

```python
from arduinobot_msgs.srv import AddTwoints
```

```
srv/AddTwoints.srv ──rosidl (colcon build)──▶ Python class + C++ class + serialisation code
```

Why use generated interfaces instead of writing classes by hand, or sending loose data like JSON:
- **One definition** for every language. A Python client can talk to a C++ server.
- **Fixed types**, so mistakes show up immediately instead of silently.
- **Fast** binary encoding.
- ROS tools (`ros2 interface show`, `ros2 service call`) understand the type with no extra code.

Interfaces live in their **own package** because code generation needs CMake (`ament_cmake`), and so that any package can use them without depending on each other's code.

## Build setup

**`CMakeLists.txt`**
```cmake
find_package(rosidl_default_generators REQUIRED)   # provides rosidl_generate_interfaces()
find_package(std_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "srv/AddTwoints.srv"          # add new .srv / .msg files here
  DEPENDENCIES std_msgs
)
```

**`package.xml`**
```xml
<depend>std_msgs</depend>
<depend>rosidl_default_generators</depend>   <!-- code generator, needed to build -->
<depend>rosidl_default_runtime</depend>      <!-- needed to use the generated code -->
<member_of_group>rosidl_interface_packages</member_of_group>   <!-- required for interface packages -->
```

The official ROS 2 tutorial declares the generator as `<buildtool_depend>` and the runtime as `<exec_depend>`. `<depend>` covers both, so it works too.

## Build

```bash
colcon build --packages-select arduinobot_msgs
source install/setup.bash
```

Build this package **before** any package that uses it. A plain `colcon build` works this out automatically from the dependencies in `package.xml`.
