from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import FluentIcon, PushSettingCard

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.utils import os_utils
from one_dragon.utils.log_utils import log
from one_dragon_qt.services.app_setting.app_setting_provider import GroupIdMixin
from one_dragon_qt.utils.config_utils import get_prop_adapter
from one_dragon_qt.widgets.setting_card.combo_box_setting_card import (
    ComboBoxSettingCard,
)
from one_dragon_qt.widgets.setting_card.help_card import HelpCard
from one_dragon_qt.widgets.setting_card.spin_box_setting_card import SpinBoxSettingCard
from one_dragon_qt.widgets.setting_card.switch_setting_card import SwitchSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from zzz_od.application.hollow_zero.lost_void import lost_void_const
from zzz_od.application.hollow_zero.lost_void.lost_void_challenge_config import (
    LostVoidChallengeConfig,
    get_all_lost_void_challenge_config,
)
from zzz_od.application.hollow_zero.lost_void.lost_void_config import (
    LostVoidConfig,
    LostVoidScheduleEnum,
    LostVoidTaskEnum,
)
from zzz_od.application.hollow_zero.lost_void.lost_void_run_record import (
    LostVoidRunRecord,
)

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext


class LostVoidSettingInterface(VerticalScrollInterface, GroupIdMixin):

    def __init__(self, ctx: ZContext):
        super().__init__(
            content_widget=None,
            object_name="lost_void_setting_interface",
            nav_text_cn="迷失之地配置",
        )

        self.ctx: ZContext = ctx

    def get_content_widget(self) -> QWidget:
        # 创建一个容器 widget 用于水平排列
        col_widget = QWidget(self)
        col_layout = QHBoxLayout(col_widget)
        col_layout.setContentsMargins(0, 0, 0, 0)
        col_widget.setLayout(col_layout)

        # 将左侧和右侧的 widget 添加到主布局中，并均分空间
        col_layout.addWidget(self._get_left_opts(), stretch=1)
        col_layout.addWidget(self._get_right_opts(), stretch=1)

        return col_widget

    def _get_left_opts(self) -> QWidget:
        # 创建左侧的垂直布局容器
        left_widget = QWidget(self)
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_widget.setLayout(left_layout)

        self.help_opt = HelpCard(url='https://one-dragon.com/zzz/zh/feat/feat_one_dragon/lost_void.html')
        left_layout.addWidget(self.help_opt)

        self.mission_opt = ComboBoxSettingCard(
            icon=FluentIcon.GAME,  # 选择与挑战相关的图标
            title='挑战副本',
            content='选择副本',
        )
        left_layout.addWidget(self.mission_opt)

        self.ether_activity_opt = SwitchSettingCard(
            icon=FluentIcon.GAME,
            title='自动选满以太活性',
            content='勾选所有已解锁词条，会提高挑战难度',
        )
        self.ether_activity_opt.hide()
        left_layout.addWidget(self.ether_activity_opt)
        self.mission_opt.value_changed.connect(self._update_ether_activity_visibility)

        self.task_type_opt = ComboBoxSettingCard(
            icon=FluentIcon.CALENDAR,  # 选择与时间相关的图标
            title='刷取目标',
            options_enum=LostVoidTaskEnum
        )
        self.task_type_opt.value_changed.connect(self._update_run_record_display)
        left_layout.addWidget(self.task_type_opt)

        self.weekly_plan_times_opt = SpinBoxSettingCard(
            icon=FluentIcon.CALENDAR,  # 选择与时间相关的图标
            title='每周通关目标',
            content='本周累计通关次数，失败不计入',
        )
        self.weekly_plan_times_opt.value_changed.connect(self._update_run_record_display)
        self.weekly_plan_times_opt.setVisible(False)
        left_layout.addWidget(self.weekly_plan_times_opt)

        left_layout.addStretch(1)
        return left_widget

    def _get_right_opts(self) -> QWidget:
        # 创建右侧的垂直布局容器
        right_widget = QWidget(self)
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_widget.setLayout(right_layout)

        self.run_record_opt = PushSettingCard(
            icon=FluentIcon.SYNC,
            title='运行记录',
            text='重置记录'
        )
        self.run_record_opt.clicked.connect(self._on_reset_record_clicked)
        right_layout.addWidget(self.run_record_opt)

        self.challenge_config_opt = ComboBoxSettingCard(
            icon=FluentIcon.SETTING,  # 选择与设置相关的图标
            title='挑战配置', content='选择角色、鸣徽和事件',
        )
        right_layout.addWidget(self.challenge_config_opt)

        self.weekly_schedule_opt = ComboBoxSettingCard(
            icon=FluentIcon.CALENDAR,
            title='每周刷取日',
            content='只在选定当天刷到周目标，不设每日上限',
            options_enum=LostVoidScheduleEnum,
            tooltip='按游戏每日刷新时间换日。一条龙和手动运行均遵守此设置。',
        )
        self.weekly_schedule_opt.value_changed.connect(self._update_run_record_display)
        right_layout.addWidget(self.weekly_schedule_opt)

        self.daily_plan_times_opt = SpinBoxSettingCard(
            icon=FluentIcon.CALENDAR,
            title='每日通关上限',
            content='当天达到上限后暂停，下一次刷取日继续',
        )
        right_layout.addWidget(self.daily_plan_times_opt)

        right_layout.addStretch(1)
        return right_widget

    def on_interface_shown(self) -> None:
        """
        子界面显示时 进行初始化
        :return:
        """
        super().on_interface_shown()
        self.config: LostVoidConfig = self.ctx.run_context.get_config(
            app_id=lost_void_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=self.group_id,
        )
        self.run_record: LostVoidRunRecord = self.ctx.run_context.get_run_record(
            instance_idx=self.ctx.current_instance_idx,
            app_id=lost_void_const.APP_ID,
        )

        self._update_mission_options()
        self._update_challenge_config_options()
        self.challenge_config_opt.init_with_adapter(get_prop_adapter(self.config, 'challenge_config'))

        self.mission_opt.init_with_adapter(get_prop_adapter(self.config, 'mission_name'))
        self.ether_activity_opt.init_with_adapter(get_prop_adapter(self.config, 'auto_select_ether_activity'))
        self._update_ether_activity_visibility()
        self.weekly_schedule_opt.init_with_adapter(get_prop_adapter(self.config, 'weekly_schedule'))
        self._update_run_record_display()

        self.daily_plan_times_opt.init_with_adapter(get_prop_adapter(self.config, 'daily_plan_times'))
        self.task_type_opt.init_with_adapter(get_prop_adapter(self.config, 'extra_task'))
        self.weekly_plan_times_opt.init_with_adapter(get_prop_adapter(self.config, 'weekly_plan_times'))

    def _update_ether_activity_visibility(self) -> None:
        self.ether_activity_opt.setVisible(self.config.mission_name == '矩阵行动')

    def _update_run_record_display(self) -> None:
        record = self.run_record
        today = record.get_current_dt()
        same_week = os_utils.get_sunday_dt(record.dt) == os_utils.get_sunday_dt(today)
        daily = record.daily_run_times if record.dt == today else 0
        weekly = record.weekly_run_times if same_week else 0
        content = f'今日通关 {daily} 次，本周通关 {weekly} 次'
        if same_week and record.is_finished_by_week:
            content = f'周目标已完成 · {content}'
        elif not record.is_scheduled_today:
            content = f'今天不刷取 · {content}'
        self.run_record_opt.setContent(content)
        self.daily_plan_times_opt.setVisible(self.config.use_daily_limit)
        self.weekly_plan_times_opt.setVisible(self.config.extra_task == LostVoidTaskEnum.WEEKLY_PLAN_TIMES.value.value)

    def _update_mission_options(self) -> None:
        self.mission_opt.blockSignals(True)
        mission_list: list[str] = self.ctx.compendium_service.get_lost_void_mission_name_list()
        opt_list = [
            ConfigItem(mission_name)
            for mission_name in mission_list
        ]
        self.mission_opt.set_options_by_list(opt_list)
        self.mission_opt.blockSignals(False)

    def _update_challenge_config_options(self) -> None:
        """
        更新已有的yml选项
        :return:
        """
        config_list: list[LostVoidChallengeConfig] = get_all_lost_void_challenge_config()
        opt_list = [
            ConfigItem(config.module_name, config.module_name)
            for config in config_list
        ]
        self.challenge_config_opt.set_options_by_list(opt_list)

    def _on_reset_record_clicked(self) -> None:
        self.run_record.reset_record()
        self.run_record.reset_for_weekly()
        log.info('重置成功')
        self._update_run_record_display()
