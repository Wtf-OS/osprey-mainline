with open(r'C:\Users\mrtol\AndroidStudioProjects\osprey\trace_01.txt', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

current_thread = None
current_stack = []

for line in lines:
    if line.startswith('"'):
        if current_thread:
            print(f'{current_thread}:')
            for s in current_stack[:8]:
                print('   ', s)
        current_thread = line.strip()
        current_stack = []
    elif line.strip().startswith('at '):
        current_stack.append(line.strip())

if current_thread:
    print(f'{current_thread}:')
    for s in current_stack[:8]:
        print('   ', s)
