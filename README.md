# MIRA 本地图文检索

这里保留 MIRA 的数据库构建、检索调用、接口、可视化、页面与启动代码。出于资料授权考虑，仓库不附课程模型、权重、图库、原始装饰素材、实验输出或报告。此副本不能单独启动。仅在获得许可后发布，未指定开源许可证。

## 本地复现

1. 在仓库外另建运行目录。将此目录的内容复制进去，保留 tests、templates、static 三个子目录。
2. 从有权使用的 MIRA_submission.zip 根层复制 image_encoder.py、text_encoder.py、clip.py、helpers.py、preprocess_image.py、preprocess_text.py。复制完整 database、evidence 和 static/img 到对应位置。请使用已完成的课程实现，空白模板无法计算特征。database 包含百张图片、metadata.json 和两份特征矩阵。evidence 包含测试夹具和可写输出目录。
3. 从教师的完整 Project 4 学生包取得 openclip.npz，放在 clip.py 同级。P1 仅图像权重不适用。授权资料保留在仓库外。
4. 在运行目录打开 PowerShell。使用 Python 3.12 安装依赖。

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m pip check
```

双击 Start-MIRA.bat，打开 http://127.0.0.1:8000/ 。访问 /health 检查 total=100。输入 a panda 或上传 database/images/08.jpg。使用期间保留服务窗口，Ctrl+C 停止。命令行启动也可执行以下命令。

```powershell
& .\.venv\Scripts\python.exe -B -m uvicorn jiekou:app --host 127.0.0.1 --port 8000
```

使用 tests/verify100.py 核对配对特征。服务运行时用 tests/cross_browser.py 检查本机 Chrome 和 Edge。tests/restart100.py 在重启前后分别传 before 和 after。不要直接执行无参数 build_database.py，其默认清单在本仓库之外。
