import subprocess
# 使用subprocess.run替代已弃用的os.system调用，通过参数列表传递命令避免shell解析风险
subprocess.run([
    "streamlink",
    "https://live.bilibili.com/27519423?live_from=84002&spm_id_from=333.337.0.0",
    "--player",
    "/usr/bin/mpv",
    "-a",
    "--vid=no",
    "best"
])
