from mochan.core.robot import Robot
from mochan.config import get_robot_config


def main():
    """程序入口"""
    # 从配置文件加载配置
    config = get_robot_config()
    
    # 创建机器人实例
    robot = Robot(config)
    
    try:
        # 初始化
        robot.initialize()
        
        # 运行主循环
        robot.run()
        
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"发生错误: {e}")
    finally:
        # 清理资源
        robot.stop()
        print("机器人已停止")


if __name__ == '__main__':
    main()
