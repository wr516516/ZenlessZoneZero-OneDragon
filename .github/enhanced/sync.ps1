param([switch]$Publish)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$upstream = 'OneDragon-Anything/ZenlessZoneZero-OneDragon'
$fork = 'wr516516/ZenlessZoneZero-OneDragon'
$root = (Resolve-Path "$PSScriptRoot/../..").Path.Replace('\', '/')
$bot = @('-c', 'user.name=github-actions[bot]', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com')
$managed = @('.github/enhanced', '.github/workflows')
$prefix = 'ci(fork): 重建增强版'

function Set-Stage([string]$Message) {
    Write-Host $Message
    if ($Publish) {
        "SYNC_REASON=$Message" >> $env:GITHUB_ENV
        "- $Message" >> $env:GITHUB_STEP_SUMMARY
    }
}

function Get-UpstreamCommit([string]$Ref) {
    git -C $root fetch --no-tags "https://github.com/$upstream.git" $Ref
    git -C $root rev-parse 'FETCH_HEAD^{commit}'
}

function Get-Selection {
    $source = Get-Content -Raw -Encoding utf8 -LiteralPath "$PSScriptRoot/prs.json"
    $entries = ConvertFrom-Json -InputObject $source -NoEnumerate
    if ($entries -isnot [array]) { throw '配置必须是 JSON 数组。' }
    $seen = @{}
    foreach ($entry in $entries) {
        $number = $entry
        $pin = $null
        if ($entry -is [pscustomobject]) {
            $number = $entry.number
            $pin = $entry.sha
            if ($pin -isnot [string] -or $pin -cnotmatch '^[0-9a-f]{40}$') {
                throw '固定版本请填写完整的 40 位小写提交号。'
            }
        }
        if ($number -isnot [long] -and $number -isnot [int] -or $number -le 0 -or $seen.ContainsKey("$number")) {
            throw 'PR 编号必须是正整数且不能重复。'
        }
        $seen["$number"] = $true
        [pscustomobject]@{ Number = $number; Pin = $pin }
    }
}

function Get-MainCommit([string]$Current, [string]$Official) {
    $base = git -C $root merge-base $Current $Official
    if ($base -eq $Official) { return $Current }
    $other = git -C $root diff --name-only $base $Current -- . ':(exclude).github/enhanced' ':(exclude).github/workflows'
    if ($other) { throw "main 有额外改动，为避免覆盖停止同步：$other" }
    $collision = git -C $root ls-tree -r --name-only $Official -- .github/enhanced .github/workflows/fork-enhanced.yml
    if ($collision) { throw "官方仓库开始使用增强版保留路径：$collision" }

    $previousIndex = $env:GIT_INDEX_FILE
    $env:GIT_INDEX_FILE = [IO.Path]::Combine([IO.Path]::GetTempPath(), [IO.Path]::GetRandomFileName()).Replace('\', '/')
    try {
        git -C $root read-tree $Official
        git -C $root restore --source=$Current --staged --ignore-skip-worktree-bits -- @managed
        $tree = git -C $root write-tree
        git -C $root @bot commit-tree $tree -p $Current -p $Official -m "ci(fork): 同步官方 main $($Official.Substring(0, 10))"
    } finally {
        Remove-Item -LiteralPath $env:GIT_INDEX_FILE -ErrorAction SilentlyContinue
        $env:GIT_INDEX_FILE = $previousIndex
    }
}

function Merge-Selection([string]$Base, [object]$Entry) {
    $number = $Entry.Number
    Set-Stage "检查官方 PR #$number 的状态与版本"
    $pr = gh api "repos/$upstream/pulls/$number" | ConvertFrom-Json
    if ($pr.base.ref -ne 'main') { throw "PR #$number 的目标不是 main。" }
    if ($pr.merged) {
        Set-Stage "PR #$number 已被官方合并，跳过。"
        return $Base
    }
    $head = Get-UpstreamCommit "refs/pull/$number/head"
    if ($head -ne $pr.head.sha -or ($Entry.Pin -and $Entry.Pin -ne $head)) {
        Set-Stage "PR #$number 的提交已变化，请复核后更新配置。"
        throw "实际提交：$head"
    }
    Merge-Enhancement $Base $head "官方 PR #$number"
}

function Get-Mods {
    $source = Get-Content -Raw -Encoding utf8 -LiteralPath "$PSScriptRoot/mods.json"
    $mods = ConvertFrom-Json -InputObject $source -NoEnumerate
    if ($mods -isnot [array]) { throw 'mods.json 必须是 JSON 数组。' }
    $seen = @{}
    foreach ($mod in $mods) {
        $branch = $mod.branch
        if ($mod -isnot [pscustomobject] -or $branch -isnot [string] -or
            $branch -cnotmatch '\Amods/[a-z0-9][a-z0-9_-]*\z' -or $seen.ContainsKey($branch)) {
            throw '定制分支须使用 mods/名称 格式，名称限小写字母、数字、短横线和下划线，且不能重复。'
        }
        if ($mod.sha -isnot [string] -or $mod.sha -cnotmatch '\A[0-9a-f]{40}\z') {
            throw "$branch 必须指定完整的 40 位小写提交号。"
        }
        $seen[$branch] = $true
        $mod
    }
}

function Merge-Mod([string]$Base, [object]$Mod) {
    $branch = $Mod.branch
    $pin = $Mod.sha
    Set-Stage "检查本 Fork 的 $branch 版本"
    git -C $root fetch --no-tags "https://github.com/$fork.git" "refs/heads/$branch"
    $tip = git -C $root rev-parse 'FETCH_HEAD^{commit}'
    if ((git -C $root merge-base $pin $tip) -ne $pin) {
        throw "指定版本 $pin 不在本 Fork 的 $branch 分支历史中。"
    }
    Merge-Enhancement $Base $pin "定制分支 $branch"
}

function Merge-Enhancement([string]$Base, [string]$Head, [string]$Label) {
    Set-Stage "合入 $Label ($Head)"
    $PSNativeCommandUseErrorActionPreference = $false
    $result = @(git -C $root merge-tree --write-tree $Base $Head)
    $status = $LASTEXITCODE
    $PSNativeCommandUseErrorActionPreference = $true
    if ($status -ne 0) {
        Set-Stage "$Label 合入失败，请检查冲突。本次增强版未发布。"
        throw ($result -join "`n")
    }
    $tree = $result[0]
    $blocked = git -C $root diff --name-only $Base $tree -- .github
    if ($blocked) { throw "不允许通过 $Label 更改 .github：$blocked" }
    git -C $root @bot commit-tree $tree -p $Base -p $Head -m "ci(fork): 应用$Label"
}

if ($Publish) {
    $remote = git -C $root remote get-url --push origin
    if ($env:GITHUB_REPOSITORY -ne $fork -or $env:GITHUB_REF -ne 'refs/heads/main' -or
        $remote -notin @("https://github.com/$fork", "https://github.com/$fork.git")) {
        throw '仅允许从指定 Fork 的 main 工作流发布。'
    }
}
Set-Stage '检查配置并同步官方 main'
$selection = @(Get-Selection)
$mods = @(Get-Mods)
$current = git -C $root rev-parse HEAD
$official = Get-UpstreamCommit 'refs/heads/main'
$main = Get-MainCommit $current $official
if ($Publish -and $main -ne $current) {
    git -C $root push origin "${main}:refs/heads/main"
}
Set-Stage "官方版本：$official"
$candidate = $main
foreach ($entry in $selection) {
    $candidate = Merge-Selection $candidate $entry
}
foreach ($mod in $mods) {
    $candidate = Merge-Mod $candidate $mod
}
$tree = git -C $root rev-parse "${candidate}^{tree}"
Set-Stage "核对增强版内容：$tree"
git -C $root diff --stat $main $tree
if (!$Publish) { return }

$refs = git -C $root ls-remote origin refs/heads/main refs/heads/enhanced
if ($refs -notcontains "$main`trefs/heads/main") { throw 'main 已更新，请重新运行。' }
$old = $refs | Where-Object { $_.EndsWith("`trefs/heads/enhanced") }
$parents = @('-p', $main)
if ($old) {
    $previous = $old.Split("`t")[0]
    $subject = git -C $root log -1 --format=%s $previous
    if ($subject -ne $prefix) { throw 'enhanced 包含手工提交，停止发布以免覆盖。' }
    if ((git -C $root rev-parse "${previous}^{tree}") -eq $tree) {
        Set-Stage '增强版内容未变化，不重复提交。'
        return
    }
    $parents = @('-p', $previous, '-p', $main)
}
$details = git -C $root log --first-parent --format='%s %P' "$main..$candidate"
$message = "官方 main: $official`n$($details -join "`n")"
$release = git -C $root @bot commit-tree $tree @parents -m $prefix -m $message
Set-Stage '推送增强版，不使用强制推送'
git -C $root push origin "${release}:refs/heads/enhanced"
Set-Stage "已发布 enhanced：$release"
