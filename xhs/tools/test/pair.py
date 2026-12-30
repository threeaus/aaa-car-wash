import sys
from PIL import Image
S='/private/tmp/claude-501/-Volumes-ORICO----------/8e2737a4-4e47-41e5-bc65-575dc0f01d1e/scratchpad/x/shots/'
out=sys.argv[1];box=[float(v) for v in sys.argv[2].split(',')];h=int(sys.argv[3]);R=[]
for n in sys.argv[4:]:
    r=[]
    for w in 'gx':
        i=Image.open(S+n+'_'+w+'.png').convert('RGB');i=i.crop((int(i.width*box[0]),int(i.height*box[1]),int(i.width*box[2]),int(i.height*box[3])));r.append(i.resize((int(i.width*h/i.height),h),Image.LANCZOS))
    R+=r
o=Image.new('RGB',(sum(i.width+4 for i in R),h));x=0
for i in R:o.paste(i,(x,0));x+=i.width+4
o.save(S+out);print(o.size)
