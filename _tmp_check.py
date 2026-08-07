from qfluentwidgets import SwitchButton
s = SwitchButton()
for a in sorted(dir(s)):
    if any(x in a.lower() for x in ('text', 'on', 'off', 'indicator')):
        print(a)
