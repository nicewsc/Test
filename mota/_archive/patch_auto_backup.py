p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\watchdog.py'
s = open(p, encoding='utf-8').read()

old = """if __name__ == '__main__':
    main()"""
new = """def maybe_backup():
    \"\"\"每天最多一次自动备份。\"\"\"
    import time
    stamp_file = os.path.join(HERE, 'out', 'backup_last.txt')
    try:
        last = os.path.getmtime(stamp_file)
        if time.time() - last < 24 * 3600:
            return
    except OSError:
        pass
    try:
        import backup
        backup.main()
        with open(stamp_file, 'w', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S'))
    except Exception:
        pass


if __name__ == '__main__':
    maybe_backup()
    main()"""
assert old in s, 'watchdog main guard missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('daily backup wired into watchdog')
