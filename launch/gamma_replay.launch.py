"""
gamma の記録した bag を rviz で見直す: 焼き込み → プレーヤー + 表示.

  1. replay_bake（rabbits_gui）: 元の bag から再生用 bag（<bag>.replay）と索引を作る。最新のものがあれば何もしない
  2. 焼き込みが成功したら:
     ros2 bag play <bag>.replay（--loop、--clock、一時停止で開始、joint_states → motor_joint_states）
     rabbits_gui の gamma_replay_view.launch.py（sim time。rviz2 に Command / Actual の 2 体、
     グラフ、テキスト、入力パネル、再生パネルを出す）

焼き込みが失敗したとき、プレーヤーが終わったとき、rviz2 を閉じたときは、launch 全体を終える。
再生の操作（再生 / 一時停止、速度、シーク）は rviz の再生パネルから行う。
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, EmitEvent, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction,
    RegisterEventHandler)
from launch.actions import Shutdown as ShutdownAction
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def launch_setup(context):
    # 出力先の決まりは replay_bake と同じ（末尾の / を除いて .replay を付ける）
    bag = os.path.abspath(LaunchConfiguration('bag').perform(context))
    output = bag + '.replay'

    bake = Node(
        package='rabbits_gui',
        executable='replay_bake',
        name='replay_bake',
        output='screen',
        parameters=[{
            'bag': bag,
            'force': ParameterValue(LaunchConfiguration('force_bake'), value_type=bool),
        }],
    )
    player = ExecuteProcess(
        cmd=[
            'ros2', 'bag', 'play', output,
            '--loop',                       # 末尾で終わらせない（終わるとパネルから戻れない）
            '--clock', '100',
            '--start-paused',
            '--disable-keyboard-controls',
            '--rate', LaunchConfiguration('rate'),
            '--read-ahead-queue-size', '5000',
            '--remap', '/joint_states:=/motor_joint_states',
        ],
        output='screen',
        on_exit=ShutdownAction(reason='the bag player exited'),
    )
    view = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('rabbits_gui'), 'launch', 'gamma_replay_view.launch.py')),
        launch_arguments={
            'replay_index': os.path.join(output, 'replay_index.yaml'),
        }.items(),
    )

    def after_bake(event, _context):
        if event.returncode == 0:
            return [player, view]
        return [EmitEvent(event=Shutdown(reason='replay_bake failed'))]

    return [bake, RegisterEventHandler(OnProcessExit(target_action=bake, on_exit=after_bake))]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'bag', description='記録した bag（元の bag）のフォルダ。再生用 bag は <bag>.replay にできる'),
        DeclareLaunchArgument(
            'rate', default_value='1.0', description='再生の速度の初期値。再生パネルで変えられる'),
        DeclareLaunchArgument(
            'force_bake', default_value='false',
            description='再生用 bag が最新でも作り直す'),
        OpaqueFunction(function=launch_setup),
    ])
