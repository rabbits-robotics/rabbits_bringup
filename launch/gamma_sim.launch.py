"""
gamma を偽ファーム（rabbits_sim）で動かし、rviz のモデルで指令を確かめる.

偽ファーム → robot_bridge（device = pty のリンク）→ rabbits_gui の gamma_rviz.launch.py
（Command / Actual の 2 体: ミキサー × 2 + robot_state_publisher × 2 + imu_footprint_node + rviz2）、
操作は gamepad か game_client。実機は gamma.launch.py（device を実機のポートに替えるだけ）。
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, IncludeLaunchDescription, RegisterEventHandler, Shutdown, TimerAction)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EqualsSubstitution, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    bridge_config = os.path.join(
        get_package_share_directory('rabbits_bridge'), 'config', 'gamma.yaml')
    sim_config = os.path.join(
        get_package_share_directory('rabbits_sim'), 'config', 'gamma.yaml')
    linkage_config = os.path.join(
        get_package_share_directory('rabbits_description'), 'config', 'gamma_linkage.yaml')
    interface_launch = os.path.join(
        get_package_share_directory('rabbits_interface'), 'launch')
    gui_launch = os.path.join(
        get_package_share_directory('rabbits_gui'), 'launch', 'gamma_rviz.launch.py')

    args = [
        DeclareLaunchArgument(
            'input', default_value='gamepad',
            description='操作の入力: gamepad | game_client | none'),
        DeclareLaunchArgument(
            'rviz', default_value='true', description='rviz2 を起動する'),
        DeclareLaunchArgument(
            'link_path', default_value='/tmp/gamma_fake',
            description='偽ファームの pty へのシンボリックリンク（robot_bridge の device）'),
        DeclareLaunchArgument(
            'follow_neck_pitch_roll', default_value='false',
            description='偽ファームが首の Pitch / Roll を指令に追従させる（確認用。実機のファームは送らない）'),
        DeclareLaunchArgument(
            'gamepad', default_value='dualshock4',
            description='gamepad の軸とボタンの番号の組（rabbits_interface の config/gamepad/<名前>.yaml）'),
    ]
    input_is = {name: IfCondition(EqualsSubstitution(LaunchConfiguration('input'), name))
                for name in ('gamepad', 'game_client')}

    fake_node = Node(
        package='rabbits_sim',
        executable='gamma_fake_node',
        name='gamma_fake_node',
        output='screen',
        parameters=[sim_config, linkage_config, {
            'link_path': LaunchConfiguration('link_path'),
            'follow_neck_pitch_roll': LaunchConfiguration('follow_neck_pitch_roll'),
        }],
    )

    # 偽ファームが終わったら（設定不足、pty の失敗、Ctrl-C）全体を落とす。bridge だけが残って別のエラーを出さないように
    stop_on_fake_exit = RegisterEventHandler(OnProcessExit(
        target_action=fake_node,
        on_exit=[Shutdown(reason='gamma_fake_node exited')],
    ))

    # 偽ファームがリンクを作ってから bridge を起動する
    bridge_node = TimerAction(
        period=1.0,
        actions=[Node(
            package='rabbits_bridge',
            executable='robot_bridge_node',
            name='robot_bridge',
            output='screen',
            parameters=[bridge_config, {'device': LaunchConfiguration('link_path')}],
            # Actual は motor_joint_states、Command は motor_commands（rabbits_gui のミキサーへ）
            remappings=[('joint_states', 'motor_joint_states')],
        )],
    )

    # Command / Actual の 2 体表示（ミキサー × 2 + robot_state_publisher × 2 + imu_footprint_node + rviz2）
    gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gui_launch),
        launch_arguments={'rviz': LaunchConfiguration('rviz')}.items(),
    )

    gamepad = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(interface_launch, 'gamepad.launch.py')),
        launch_arguments={'gamepad': LaunchConfiguration('gamepad')}.items(),
        condition=input_is['gamepad'],
    )
    game_client = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(interface_launch, 'game_client.launch.py')),
        condition=input_is['game_client'],
    )

    return LaunchDescription(
        args + [fake_node, stop_on_fake_exit, bridge_node, gui, gamepad, game_client])
