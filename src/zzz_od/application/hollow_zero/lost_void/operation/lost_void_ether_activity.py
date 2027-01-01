from typing import ClassVar

import cv2
from cv2.typing import MatLike

from one_dragon.base.geometry.point import Point
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import cv2_utils
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation


class LostVoidEtherActivity(ZOperation):
    """逐页补选当前副本已解锁的以太活性，停留在入口等待编队。"""

    SCREEN: ClassVar[str] = '迷失之地-矩阵行动'
    LIST: ClassVar[str] = '区域-以太活性列表'
    BADGES: ClassVar[str] = '区域-以太活性勾选'

    def __init__(self, ctx: ZContext, screen_name: str = SCREEN) -> None:
        super().__init__(ctx, op_name=f'{screen_name}-自动选满以太活性', timeout_seconds=60)
        self.screen_name: str = screen_name
        self.pending_y: int | None = None  # 上次点击的圆圈中心，勾选区域内的纵坐标
        self.page_before_drag: MatLike | None = None
        self.opened: bool = False

    def handle_init(self) -> None:
        self.pending_y = None
        self.page_before_drag = None
        self.opened = False

    @staticmethod
    def read_badges(image: MatLike) -> list[tuple[Point, str]]:
        """从 RGB 勾选区域定位完整图标，返回相对中心及状态。滑动后行高偏移，不能按行号点击。"""
        green = cv2.inRange(image, (0, 100, 0), (160, 255, 95))
        gray = cv2.inRange(image, (56, 56, 56), (114, 114, 114))
        icons = cv2.bitwise_or(green, gray)
        rows = []
        for x, y, width, height, pixels in cv2.connectedComponentsWithStats(icons)[2][1:]:
            if not (31 <= width <= 43 and 31 <= height <= 43 and pixels >= 250):
                continue
            cx, cy = int(x + width // 2), int(y + height // 2)
            # 活性图标圆心在勾选区域宽度的约八成处，周期增益圆心偏左，不能当作活性词条。
            if not 0.76 <= cx / image.shape[1] <= 0.86 or y == 0 or y + height == image.shape[0]:
                continue
            ring = cv2.countNonZero(green[y:y + height, x:x + width])
            tick = cv2.countNonZero(green[cy - 9:cy + 10, cx - 9:cx + 10])
            score = cv2.countNonZero(green[y:y + height, :x - 3])
            # 空心绿圈和绿色对勾共用外环，只在中心和左侧加分数字都没有绿色时点击。
            if ring < 20:
                state = '锁定'
            elif tick >= 40 and score >= 60:
                state = '已选'
            elif ring >= 300 and tick < 8 and score < 15:
                state = '未选'
            else:
                state = '未知'
            rows.append((Point(cx, cy), state))
        return rows

    @operation_node(name='展开以太活性', is_start_node=True)
    def open_panel(self) -> OperationRoundResult:
        if self.check_and_update_current_screen(screen_name_list=[self.screen_name]) != self.screen_name:
            return self.round_retry(f'等待{self.screen_name}入口', wait=0.5)

        # 战线肃清的低难度没有活性入口，等待界面稳定后保留原难度继续。
        if self.screen_name == '迷失之地-战线肃清':
            button = self.ctx.screen_loader.get_area(self.screen_name, '按钮-以太活性')
            icon = cv2_utils.crop_image_only(self.last_screenshot, button.rect)
            if cv2.countNonZero(cv2.inRange(icon, (100, 150, 0), (255, 255, 115))) < 100:
                if self.opened or self.node_retry_times == 0:
                    return self.round_retry('等待以太活性入口', wait=0.5)
                return self.round_success('当前难度没有以太活性入口', wait=0)

        area = self.ctx.screen_loader.get_area(self.screen_name, self.BADGES)
        rows = self.read_badges(cv2_utils.crop_image_only(self.last_screenshot, area.rect))
        if len(rows) >= 3:
            # 特遣调查有十五项，重新展开时可能保留上次滚动位置。
            for _ in range(4):
                self.scroll_area(self.screen_name, self.LIST, direction='up')
            return self.round_success('列表已展开', wait=0.5)
        if self.opened or rows:
            return self.round_retry('等待以太活性列表展开', wait=0.5)
        result = self.round_by_click_area(self.screen_name, '按钮-以太活性', retry_wait=0.5)
        if not result.is_success:
            return result
        self.opened = True
        return self.round_wait('展开以太活性列表', wait=0.6)

    @node_from(from_name='展开以太活性', status='列表已展开')
    @operation_node(name='勾选已解锁词条')
    def select_rows(self) -> OperationRoundResult:
        if self.check_and_update_current_screen(screen_name_list=[self.screen_name]) != self.screen_name:
            return self.round_retry(f'等待{self.screen_name}入口', wait=0.5)

        rect = self.ctx.screen_loader.get_area(self.screen_name, self.BADGES).rect
        rows = self.read_badges(cv2_utils.crop_image_only(self.last_screenshot, rect))
        # 四行视口滚动中可能只有三行完整可见，边缘的半行交给下一屏。
        centers = sorted(p.y for p, _ in rows)
        # 同屏相邻圆心相距约 113 像素。间距过大表示漏识别了完整的一行。
        gaps = [b - a for a, b in zip([0, *centers], [*centers, rect.height], strict=True)]
        if len(rows) < 3 or max(gaps) > 140 or any(state == '未知' for _, state in rows):
            return self.round_retry('以太活性图标未识别完整', wait=0.4)

        if self.pending_y is not None:
            if not any(abs(p.y - self.pending_y) <= 5 and state == '已选' for p, state in rows):
                return self.round_retry('等待以太活性勾选生效', wait=0.4)
            self.pending_y = None

        for point, state in rows:
            if state != '未选':
                continue
            if not self.ctx.controller.click(pos=Point(rect.x1 + point.x, rect.y1 + point.y)):
                return self.round_retry('点击以太活性失败', wait=0.4)
            self.pending_y = point.y
            return self.round_wait('勾选以太活性', wait=0.5)

        arrow = self.ctx.screen_loader.get_area(self.screen_name, '区域-以太活性下箭头')
        indicator = cv2_utils.crop_image_only(self.last_screenshot, arrow.rect)
        has_more = cv2.countNonZero(cv2.inRange(indicator, (190, 190, 190), (255, 255, 255))) >= 60

        # 锁定行的图标完全相同，用词条文字确认翻页，避免遇到锁就提前结束。
        area = self.ctx.screen_loader.get_area(self.screen_name, self.LIST)
        page = cv2_utils.crop_image_only(self.last_screenshot, area.rect)
        text = cv2.inRange(page, (155, 155, 155), (255, 255, 255))
        stalled = (
            self.page_before_drag is not None
            and cv2.countNonZero(cv2.absdiff(text, self.page_before_drag)) < 1000
        )
        # 下箭头可能暂时消失，须同时确认拖动后画面不再变化。
        if stalled and not has_more:
            return self.round_success('已选满可用以太活性', wait=0)
        self.page_before_drag = text
        self.scroll_area(self.screen_name, self.LIST, start_ratio=0.75, end_ratio=0.25)
        if stalled:
            return self.round_retry('以太活性列表未滚动', wait=0.6)
        return self.round_wait('检查下一页以太活性', wait=0.6)
