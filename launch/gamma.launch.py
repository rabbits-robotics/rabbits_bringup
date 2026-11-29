"""
gamma の実機を動かす: robot_bridge（実機のシリアル）+ 操作ノード（+ 任意で rviz）.

input:=game_client のときはゲームモジュール（トランシーバーモジュール）の UART を読む
transceiver_module_bridge も上げる（game_device）。

偽ファームで動かすときは gamma_sim.launch.py。構成の違いは device だけ。
rviz:=true のときは rabbits_gui の gamma_rviz.launch.py（Command / Actual の 2 体表示）を include する。
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, EmitEvent, IncludeLaunchDescription,
                            RegisterEventHandler)
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EqualsSubstitution, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    bridge_config = os.path.join(
        get_package_share_directory('rabbits_bridge'), 'config', 'gamma.yaml')
    interface_launch = os.path.join(
        get_package_share_directory('rabbits_interface'), 'launch')
    gui_launch = os.path.join(
        get_package_share_directory('rabbits_gui'), 'launch', 'gamma_rviz.launch.py')

    args = [
        DeclareLaunchArgument(
            'device', default_value='/dev/ttyUSB0',
            description='ファームのシリアル（USB-UART 変換。/dev/ttyUSB0 か /dev/serial/by-id/... で固定）'),
        DeclareLaunchArgument(
            'input', default_value='gamepad',
            description='操作の入力: gamepad | game_client | none'),
        DeclareLaunchArgument(
            'game_device', default_value='/dev/ttyAMA0',
            description='ゲームモジュールの UART（input:=game_client のとき）。'
                        'Pi 5 は GPIO14/15 の /dev/ttyAMA0（config.txt に dtparam=uart0=on）'),
        DeclareLaunchArgument(
            'rviz', default_value='false',
            description='rabbits_gui の 2 体表示（ミキサー + robot_state_publisher + rviz2）も起動する'),
        DeclareLaunchArgument('gamepad', default_value='dualshock4'),
        DeclareLaunchArgument(
            'max_omni_vel', default_value='0.4',
            description='走り（既定）の並進速度 [m/s]。歩き（Ctrl / △）はその walk_scale 倍。fw の上限は 1.0'),
        DeclareLaunchArgument(
            'max_omni_rot_vel', default_value='1.0',
            description='走り（既定）の旋回速度 [rad/s]。fw の上限は 3.0'),
    ]
    speed_args = {
        'max_omni_vel': LaunchConfiguration('max_omni_vel'),
        'max_omni_rot_vel': LaunchConfiguration('max_omni_rot_vel'),
    }
    input_is = {name: IfCondition(EqualsSubstitution(LaunchConfiguration('input'), name))
                for name in ('gamepad', 'game_client')}
    with_rviz = IfCondition(LaunchConfiguration('rviz'))

    # rviz 無し: bridge が joint_states を直接出す
    bridge_node = Node(
        package='rabbits_bridge',
        executable='robot_bridge_node',
        name='robot_bridge',
        output='screen',
        parameters=[bridge_config, {'device': LaunchConfiguration('device')}],
        condition=UnlessCondition(LaunchConfiguration('rviz')),
    )
    # rviz あり: bridge → motor_joint_states（Actual）/ motor_commands（Command）→ rabbits_gui のミキサー × 2
    bridge_node_for_rviz = Node(
        package='rabbits_bridge',
        executable='robot_bridge_node',
        name='robot_bridge',
        output='screen',
        parameters=[bridge_config, {'device': LaunchConfiguration('device')}],
        remappings=[('joint_states', 'motor_joint_states')],
        condition=with_rviz,
    )
    gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gui_launch),
        condition=with_rviz,
    )

    gamepad = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(interface_launch, 'gamepad.launch.py')),
        launch_arguments={'gamepad': LaunchConfiguration('gamepad'), **speed_args}.items(),
        condition=input_is['gamepad'],
    )
    game_client = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(interface_launch, 'game_client.launch.py')),
        launch_arguments=speed_args.items(),
        condition=input_is['game_client'],
    )
    transceiver_bridge = Node(
        package='rabbits_bridge',
        executable='transceiver_module_bridge_node',
        name='transceiver_module_bridge',
        output='screen',
        parameters=[{'device': LaunchConfiguration('game_device'), 'baud': 115200}],
        condition=input_is['game_client'],
    )

    # bridge が終わったら（シリアルが開けない、USB が抜けた）launch ごと終える。
    # Pi では systemd（robot_ws/gamma の pi/gamma_launch.service）が数秒後に起動し直してつなぎ直す
    stop_with_bridge = [
        RegisterEventHandler(OnProcessExit(
            target_action=node,
            on_exit=[EmitEvent(event=Shutdown(reason='a bridge exited'))]))
        for node in (bridge_node, bridge_node_for_rviz, transceiver_bridge)
    ]

    return LaunchDescription(
        args + [bridge_node, bridge_node_for_rviz, gui, gamepad, game_client, transceiver_bridge]
        + stop_with_bridge)
