p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
s = open(p, encoding='utf-8').read()

old = """    kill_orphans()"""
new = """    kill_orphans()
    try:
        ps = ("Get-CimInstance Win32_Process -Filter \\"Name='pythonw.exe'\\" | "
              "Where-Object { $_.CommandLine -match 'live\\.py|gear_watch\\.py' } | "
              "Stop-Process -Force -ErrorAction SilentlyContinue")
        subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=20, creationflags=0x08000000)
        log('stale children cleaned')
    except Exception:
        pass"""
assert old in s, 'host kill_orphans block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('host cleans duplicate children')
