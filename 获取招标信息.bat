@echo off

REM 进入批处理文件所在目录
cd /d %~dp0

REM 激活虚拟环境并运行Python脚本
call venv\Scripts\activate.bat && python headless_tender_fetcher.py && pause