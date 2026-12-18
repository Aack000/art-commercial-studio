<#
.SYNOPSIS
    一键启动「画稿精修台 · 插画作品精修系统」前后端开发服务，支持按 q 一键停止
.DESCRIPTION
    位于仓库根目录（与 frontend/、backend/ 同层），自动校验虚拟环境与前端依赖，
    分别在新窗口启动 FastAPI 后端（8000 端口）与 Vue 3 Vite 前端（5173 端口）。
    在本控制窗口输入 q（或 Ctrl+C）即可一键清理前后端完整进程树并释放端口。
#>

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvUvicorn = Join-Path (Split-Path -Parent $RepoRoot) "runtime\.venv\Scripts\uvicorn.exe"
$FrontendDir = Join-Path $RepoRoot "frontend"

function Stop-ServiceTree {
    param(
        [Parameter(Mandatory = $false)]
        [System.Diagnostics.Process]$Process,
        [string]$Name
    )
    if ($null -eq $Process) { return }
    try {
        if (-not $Process.HasExited) {
            Write-Host "  正在停止 $Name (PID=$($Process.Id)) 及子进程..." -ForegroundColor Yellow
            & taskkill /PID $Process.Id /T /F 2>$null | Out-Null
        }
    } catch {
        # 进程已退出则忽略
    }
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  画稿精修台 · 基于多模态大模型与端云协同的插画作品精修系统" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

if (-not (Test-Path $VenvUvicorn)) {
    Write-Host "[错误] 未找到虚拟环境 uvicorn: $VenvUvicorn" -ForegroundColor Red
    Write-Host "请先确认 E:\code\program\Graduation-project\runtime\.venv 已完成依赖安装。" -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[提示] 检测到前端 node_modules 缺失，正在自动执行 npm install..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm install
    Pop-Location
}

$backendProc = $null
$frontendProc = $null

try {
    Write-Host "[1/2] 正在启动 FastAPI 后端服务 (http://127.0.0.1:8000)..." -ForegroundColor Green
    $BackendCmd = "`$Host.UI.RawUI.WindowTitle = 'ArtStudio Backend (8000)'; Set-Location '$RepoRoot'; & '$VenvUvicorn' app.main:app --reload --host 127.0.0.1 --port 8000 --app-dir backend"
    $backendProc = Start-Process powershell -ArgumentList "-NoExit", "-Command", $BackendCmd -PassThru

    Start-Sleep -Seconds 1

    Write-Host "[2/2] 正在启动 Vue 3 前端服务 (http://localhost:5173)..." -ForegroundColor Green
    $FrontendCmd = "`$Host.UI.RawUI.WindowTitle = 'ArtStudio Frontend (5173)'; Set-Location '$FrontendDir'; npm run dev"
    $frontendProc = Start-Process powershell -ArgumentList "-NoExit", "-Command", $FrontendCmd -PassThru

    Write-Host ""
    Write-Host "启动完成！访问地址：" -ForegroundColor Cyan
    Write-Host "  门户主页     : http://localhost:5173" -ForegroundColor White
    Write-Host "  独立登录页   : http://localhost:5173/login" -ForegroundColor White
    Write-Host "  后端 API文档 : http://127.0.0.1:8000/docs" -ForegroundColor White
    Write-Host "  设计基准页   : $FrontendDir\design-system-baseline.html" -ForegroundColor White
    Write-Host ""
    Write-Host "内置三层测试账号（密码统一 123456）：" -ForegroundColor Yellow
    Write-Host "  普通用户   : user      (初始余额 1,280)"
    Write-Host "  业务审核员 : reviewer  (管理员业务子角色)"
    Write-Host "  系统管理员 : admin     (最高权限 + 算力运维与降级开关)"
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host ">>> 输入 [q] 并回车（或直接按 q 键）可一键停止前后端全部服务并退出 <<<" -ForegroundColor Magenta

    while ($true) {
        $stopRequested = $false
        try {
            if ([Console]::IsInputRedirected) {
                $line = Read-Host
                if ($null -eq $line -or $line.Trim().ToLower() -eq 'q') {
                    $stopRequested = $true
                }
            } else {
                $key = [Console]::ReadKey($true)
                if ($key.KeyChar -eq 'q' -or $key.KeyChar -eq 'Q') {
                    $stopRequested = $true
                }
            }
        } catch {
            $line = Read-Host "输入 q 停止服务"
            if ($null -eq $line -or $line.Trim().ToLower() -eq 'q') {
                $stopRequested = $true
            }
        }

        if ($stopRequested) {
            break
        }
    }
} finally {
    Write-Host ""
    Write-Host "正在一键关闭前后端全部服务..." -ForegroundColor Cyan
    Stop-ServiceTree -Process $frontendProc -Name "Vue 3 前端服务 (5173)"
    Stop-ServiceTree -Process $backendProc -Name "FastAPI 后端服务 (8000)"
    Write-Host "前后端服务已全部停止，端口已释放。" -ForegroundColor Green
    Start-Sleep -Milliseconds 600
}