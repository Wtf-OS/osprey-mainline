from pathlib import Path
import os
import subprocess
import xml.etree.ElementTree as ET

root = Path('/home/debian/osprey-port/lineage')
path = root / '.repo/local_manifests/roomservice.xml'
tree = ET.parse(path)
for project in tree.getroot().findall('project'):
    if project.get('path') == 'system/qcom':
        project.set('revision', 'lineage-22.1')
tree.write(path, encoding='UTF-8', xml_declaration=True)
env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='core.autocrlf', GIT_CONFIG_VALUE_0='false')
subprocess.run(['repo', 'sync', '-c', '-d', '-j8', '--no-tags', '--no-clone-bundle'], cwd=root, env=env, check=True)
