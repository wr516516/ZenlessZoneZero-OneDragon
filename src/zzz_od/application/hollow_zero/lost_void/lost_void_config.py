from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.operation.application.application_config import ApplicationConfig


class LostVoidTaskEnum(Enum):

    # 第二个参数沿用原配置值，调整界面名称时保留已选目标。
    BOUNTY_COMMISSION = ConfigItem('完成悬赏委托', desc='本周悬赏积分达到 8000 后停止')
    EVAL_POINT = ConfigItem('刷满零号业绩', '刷满业绩点', desc='结算不再出现零号业绩时停止，即使还有丁尼')
    PERIOD_REWARD = ConfigItem('刷满周期奖励（含丁尼）', '刷满周期奖励', desc='结算时零号业绩和丁尼均未出现即停止')
    WEEKLY_PLAN_TIMES = ConfigItem('按每周通关次数', '完成周计划次数', desc='本周通关达到设定次数后停止，失败不计次')


class LostVoidScheduleEnum(Enum):
    """单日取值与游戏日的星期编号一致，周一为 1，周日为 7。"""

    DAILY = ConfigItem('每天', 0, desc='每天按通关上限刷取，完成周目标后停止')
    WEEKEND = ConfigItem('周六和周日', -1, desc='仅周六、周日刷取，每天分别计次')
    MONDAY = ConfigItem('周一', 1)
    TUESDAY = ConfigItem('周二', 2)
    WEDNESDAY = ConfigItem('周三', 3)
    THURSDAY = ConfigItem('周四', 4)
    FRIDAY = ConfigItem('周五', 5)
    SATURDAY = ConfigItem('周六', 6)
    SUNDAY = ConfigItem('周日', 7)


class LostVoidConfig(ApplicationConfig):

    def __init__(self, instance_idx: int, group_id: str):
        ApplicationConfig.__init__(
            self,
            app_id='lost_void',
            instance_idx=instance_idx,
            group_id=group_id,
        )

    @property
    def weekly_schedule(self) -> int:
        value = self.get('weekly_schedule', LostVoidScheduleEnum.DAILY.value.value)
        if type(value) is int and -1 <= value <= 7:
            return value
        return LostVoidScheduleEnum.DAILY.value.value

    @weekly_schedule.setter
    def weekly_schedule(self, new_value: int) -> None:
        self.update('weekly_schedule', new_value)

    @property
    def use_daily_limit(self) -> bool:
        return self.weekly_schedule in (LostVoidScheduleEnum.DAILY.value.value, LostVoidScheduleEnum.WEEKEND.value.value)

    @property
    def daily_plan_times(self) -> int:
        return self.get('daily_plan_times', 5)

    @daily_plan_times.setter
    def daily_plan_times(self, new_value: int):
        self.update('daily_plan_times', new_value)

    @property
    def weekly_plan_times(self) -> int:
        return self.get('weekly_plan_times', 2)

    @weekly_plan_times.setter
    def weekly_plan_times(self, new_value: int):
        self.update('weekly_plan_times', new_value)

    @property
    def extra_task(self) -> str:
        return self.get('extra_task', LostVoidTaskEnum.BOUNTY_COMMISSION.value.value)

    @extra_task.setter
    def extra_task(self, new_value: str):
        self.update('extra_task', new_value)

    @property
    def is_bounty_commission_mode(self) -> bool:
        return self.extra_task == LostVoidTaskEnum.BOUNTY_COMMISSION.value.value

    @property
    def mission_name(self) -> str:
        return self.get('mission_name', '战线肃清')

    @mission_name.setter
    def mission_name(self, new_value: str):
        self.update('mission_name', new_value)

    @property
    def auto_select_ether_activity(self) -> bool:
        return self.get('auto_select_ether_activity', False) is True

    @auto_select_ether_activity.setter
    def auto_select_ether_activity(self, value: bool) -> None:
        self.update('auto_select_ether_activity', value)

    @property
    def challenge_config(self) -> str:
        return self.get('challenge_config', '默认-成就模式')

    @challenge_config.setter
    def challenge_config(self, new_value: str):
        self.update('challenge_config', new_value)
