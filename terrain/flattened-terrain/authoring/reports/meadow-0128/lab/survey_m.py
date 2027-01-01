"""Compare the same cameras across the shipped and candidate rooms."""
from weave_m import *
from scipy.ndimage import label
def sightlines():
    s=Input()
    cameras=directions(Assets('JPN',True),s.data)
    cameras.update({'test-'+k:t for k,t in camera_set().items()})
    return s,cameras

def run_survey(names=('Terrace','Meadow')):
    s,views=sightlines()
    for name in names:
        body=s.d if name=='Terrace'else compile_body(s,4)
        photo(s.apply(body),views,'study-'+name,960,6,222)
        print(name,sha(body),len(views),flush=True)

if __name__=='__main__':run_survey(sys.argv[1:]or('Terrace','Meadow'))
