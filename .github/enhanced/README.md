# 增强版同步

## 1. 日常使用

使用 `enhanced` 分支。配置只改 Fork 的 `main` 分支上的 [prs.json](https://github.com/wr516516/ZenlessZoneZero-OneDragon/edit/main/.github/enhanced/prs.json)，不要直接向 `enhanced` 提交。修改配置后自动运行；另有北京时间每天 04:23 的计划任务。也可以在[同步工作流](https://github.com/wr516516/ZenlessZoneZero-OneDragon/actions/workflows/fork-enhanced.yml)选择 `main` 手动运行。

## 2. 选择 PR

数组顺序就是合入顺序，有依赖的放后面。编号来自官方仓库。两种写法可以混用：

```json
[
  {"number": 3178, "sha": "451243b93bfbe043bca93703ca2af0c7a91f2f96"},
  3228
]
```

- 对象锁定审核过的 PR 最新提交；如果作者更新了提交，先停下并通知，复核后再换成新的完整 SHA。
- 纯数字会持续跟随该 PR 的最新代码，**只用于信任的 PR**。执行增强版之前请审查变化。
- 删除对应条目即可撤掉补丁；空数组 `[]` 表示只保留主线。官方已合并到 `main` 的 PR 会跳过，关闭但未合并的 PR 仍可使用。

## 3. 更新和冲突

`main` 同步官方代码，保留 Fork 的 `.github/enhanced` 和 `.github/workflows`，不自动引入新的上游工作流。其他手工改动可能阻止主线同步。`enhanced` 每次从本轮主线按顺序重新计算文件内容，保留历史，不强推。工作流只合并 Git 对象，不运行 PR 代码；禁止通过 PR 改动 `.github`。合入成功不等于游戏实测通过。

主线同步与增强版发布分开进行。合入失败时 `enhanced` 保持上次成功版本，`main` 可能已更新。工作流在本 Fork 创建一个告警 Issue 并通知仓库所有者，同一故障持续期间不重复建单。查看最新失败运行的合入步骤，定位 PR 和文件；先移除有冲突的条目和依赖它的条目，或等待修复后重新运行。恢复成功会关闭告警。请保持 Fork 的 Issues 和本工作流开启，邮件由 GitHub 个人通知设置决定。

## 4. Bark 提醒

在本 Fork 的 Actions Secrets 中将 `ENHANCED_BARK_KEY` 设为 Bark 官方服务的设备密钥。密钥不写入代码或 PR 配置。云端同步失败后，推送到「一条龙增强版更新」分组，点击可查看本次运行。服务确认接收后会在告警 Issue 中记录隐藏标记，告警关闭前不再重复发送。若推送失败，下次同步仍有故障时重试。手动运行时可勾选测试选项，成功后发送一次测试通知。

首次同步成功并自动关闭告警 Issue 时，向同一分组发送「云端同步已恢复」。日常成功时保持静默。请保留告警 Issue 的打开状态直到工作流自动关闭它，提前手动关闭会跳过恢复提醒。
