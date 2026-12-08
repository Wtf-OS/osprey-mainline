from pathlib import Path
base=Path('/home/debian/osprey-port/lineage')
for rel,key,n in [('frameworks/av/media/libstagefright/MPEG4Writer.cpp','MPEG4Writer::dump(',65),('frameworks/av/media/libmediaplayerservice/MediaPlayerService.cpp','Media recorder',15),('frameworks/av/media/libmediaplayerservice/MediaRecorderClient.cpp','MediaRecorderClient::dump(',30)]:
 p=base/rel;l=p.read_text().splitlines();print('\nFILE',rel)
 for i,x in enumerate(l):
  if key.lower() in x.lower():print('\n'.join(l[max(0,i-3):i+n]))
