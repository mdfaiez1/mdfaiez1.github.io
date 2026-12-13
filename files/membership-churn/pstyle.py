import matplotlib.pyplot as plt, matplotlib as mpl
NAVY='#0B2545'; BLUE='#1F6FB2'; TEAL='#13A89E'; AMBER='#E0A100'; RED='#C8102E'; GREY='#8D99AE'; LIGHT='#E9EEF5'
PAL=[BLUE,TEAL,AMBER,'#7A4EAB',GREY,RED]
def setup():
    mpl.rcParams.update({'figure.dpi':110,'savefig.dpi':160,'font.family':'DejaVu Sans','font.size':10.5,
      'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9AA5B1','axes.titleweight':'bold',
      'axes.titlesize':13,'axes.titlelocation':'left','axes.titlepad':12,'axes.labelcolor':'#333','xtick.color':'#444','ytick.color':'#444',
      'axes.grid':True,'grid.color':'#E3E8EF','grid.linewidth':.8,'axes.axisbelow':True,'axes.prop_cycle':mpl.cycler(color=PAL),
      'legend.frameon':False,'figure.facecolor':'white','savefig.bbox':'tight'})
def save(fig,name,folder='images'):
    import os; os.makedirs(folder,exist_ok=True); fig.savefig(f'{folder}/{name}.png'); 
