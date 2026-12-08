import subprocess,time
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
def sample():
 before=time.monotonic();value=float(subprocess.check_output([adb,'-s','ZY2223C9DZ','shell','cat /proc/uptime'],timeout=20).decode().split()[0]);after=time.monotonic();return (before+after)/2,value
first=sample();time.sleep(5);second=sample();print('Host elapsed',second[0]-first[0],'phone uptime elapsed',second[1]-first[1])
