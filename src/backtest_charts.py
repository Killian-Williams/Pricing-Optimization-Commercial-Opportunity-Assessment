"""Step 9.12.11: five exportable figures and a self-contained PDF."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import FuncFormatter
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

from src.performance import MODES, METHODS, MONTHS

NAVY="#132F48"
GREEN="#006F65"
GRAY="#51677B"
AMBER="#B45224"
BLUE="#3764A0"
COLORS=[GREEN,BLUE,AMBER,"#758590"]
NAMES=["Pricing","Discount","Revenue","Random mean"]
LABELS=["Monthly limit of ten","Equal review counts"]
def pct(x):
    return "n/a" if x is None else f"{x:.1%}"


def charts(out,scores,trials,scenarios):
    plt.rcParams.update({"font.family":"DejaVu Sans","text.color":NAVY,"axes.labelcolor":GRAY,
        "xtick.color":GRAY,"ytick.color":NAVY,"font.size":11,"axes.spines.top":False,
        "axes.spines.left":False,"axes.spines.right":False,"axes.spines.bottom":False})
    index={(r["comparison_mode"],r["review_month"],r["strategy"]):r for r in scores}
    def start(page,heading,subtitle):
        fig=plt.figure(figsize=(12,7.6))
        fig.text(.055,.938,"PRICING ANALYSIS    /    RETROSPECTIVE BACKTEST",color=GREEN,weight="bold",size=10)
        fig.text(.945,.938,f"JUN–OCT 2011    /    {page:02} of 05",ha="right",color=GRAY,size=10)
        fig.text(.055,.86,heading,weight="bold",size=22)
        fig.text(.055,.807,subtitle,color=GRAY,size=11)
        return fig
    def finish(fig,name,note,sub):
        fig.add_artist(plt.Rectangle((.05,.05),.90,.119,transform=fig.transFigure,color="#EAF4F2"))
        fig.text(.067,.122,note,weight="bold",size=11)
        fig.text(.067,.079,sub,color=GRAY,size=10)
        fig.savefig(out/(name+".png"),dpi=170)
        pdf.savefig(fig)
        plt.close(fig)
    def panels(fig):
        for j,title in enumerate(LABELS):
            ax=fig.add_axes([.115+j*.455,.27,.36,.43])
            ax.set_title(title,loc="left",fontsize=13,weight="bold",color=NAVY,pad=16)
            ax.tick_params(length=0,pad=7)
            ax.set_axisbelow(True)
            yield ax
    with PdfPages(out/"Backtesting_report.pdf",metadata={"Title":"Pricing Analysis | Retrospective backtest"}) as pdf:
        a=index[MODES[1],"All","pricing"]
        for page,field,title,sub,name in [
            (1,"captured_gbp","Historical gaps captured by each strategy",
             "Observed below-reference amounts in the following month, excluding possible repricing. These are historical gaps.","01_gap_captured"),
            (2,"gap_per_review_gbp","What each review slot captured",
             "Total measurable gap divided by all selected customer-months, including customers who did not return.","02_per_review")]:
            fig=start(page,title,sub)
            for mode,ax in zip(MODES,panels(fig)):
                group=[index[mode,"All",s] for s in METHODS]
                vals=[r[field] for r in group]
                ax.barh(range(4),vals,color=COLORS,height=.47)
                ax.set_yticks(range(4),[f"{n}\n{r['reviews']:.0f} reviews" for n,r in zip(NAMES,group)],size=9)
                ax.invert_yaxis()
                ax.set_xlim(0,max(vals)*1.36)
                ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_: f"£{x:.0f}"))
                ax.grid(axis="x",color="#E1E8EC")
                for i,value in enumerate(vals):
                    ax.text(value+max(vals)*.035,i,f"£{value:,.2f}",va="center",size=10,weight="bold")
            if page==1:
                finish(fig,name,f"Pricing captured {pct(a['capture_rate'])} of £{a['opportunity_gbp']:.2f} across {a['eligible']:,} eligible customer-months.",
                       f"Equal workloads: pricing £{a['captured_gbp']:.2f}, discount £{index[MODES[1],'All','discount']['captured_gbp']:.2f}, revenue £{index[MODES[1],'All','revenue']['captured_gbp']:.2f}. Historical gaps do not represent realized revenue.")
            else:
                finish(fig,name,f"Pricing used {a['reviews']} of 50 available slots. {a['returning']} customers returned and {a['measurable']} had a measurable follow-up, counting each review month.",
                       f"{a['persistent']} of {a['persistence_denominator']} showed another actionable gap. Of {a['purchases']} subsequent purchases, {a['supported']} had a valid benchmark ({pct(a['benchmark_coverage'])}).")
        fig=start(3,"Monthly results by review date",
            "Each review month uses the following month’s purchases. Overlapping lines indicate equal amounts.")
        for mode,ax in zip(MODES,panels(fig)):
            for k in (1,0,2,3):
                values=[index[mode,m,METHODS[k]]["captured_gbp"] for m in MONTHS]
                ax.plot(range(5),values,marker=["o","s","^","D"][k],ms=[5,10,6,4][k],
                        label=NAMES[k],color=COLORS[k],linewidth=3 if k==1 else 1.8,
                        linestyle=["--","-","-",":"][k])
            ax.set_xticks(range(5),["Jun","Jul","Aug","Sep","Oct"])
            ax.set_ylim(0,380)
            ax.set_yticks([0,100,200,300],["£0","£100","£200","£300"])
            ax.grid(axis="y",color="#E1E8EC")
        handles,names=ax.get_legend_handles_labels()
        fig.legend(handles,names,loc="center",bbox_to_anchor=(.5,.205),ncol=4,frameon=False,fontsize=10)
        finish(fig,"03_monthly",f"September and October selections captured £{sum(index[MODES[0],m,'pricing']['captured_gbp'] for m in MONTHS[-2:]):.2f} of the pricing strategy’s £{a['captured_gbp']:.2f}.",
               "The October selection uses November purchases. Five retrospective cycles provide limited evidence about future performance.")
        fig=start(4,"Distribution of random selection results",
            "Each simulation combines five monthly draws without replacement within each month. The two panels use paired draws.")
        for mode,ax in zip(MODES,panels(fig)):
            v=np.array([r["captured_gbp"] for r in trials if r["comparison_mode"]==mode and r["review_month"]=="All"])
            values=[sum(v==0),sum((v>0)&(v<=10)),sum((v>10)&(v<=50)),sum((v>50)&(v<=100)),sum((v>100)&(v<=250)),sum(v>250)]
            bars=ax.bar(range(6),values,color=[GRAY]+[GREEN]*5,width=.73)
            ax.bar_label(bars,padding=4,weight="bold",size=10)
            ax.set_xticks(range(6),["£0","≤£10","≤£50","≤£100","≤£250",">£250"],fontsize=9)
            ax.set_ylim(0,1100)
            ax.grid(axis="y",color="#E1E8EC")
            ax.text(.98,.95,f"Mean  £{v.mean():.2f}\nMedian  £{np.median(v):.2f}\n95th percentile  £{np.percentile(v,95):.2f}",
                    transform=ax.transAxes,ha="right",va="top",linespacing=1.6,size=10)
        finish(fig,"04_random_distribution","Bar heights count simulations. Each positive interval excludes the previous upper bound.",
               "1,000 runs per comparison, seed 22632. The percentile range describes random draws, not a forecast interval.")
        fig=start(5,"Sensitivity to the benchmark and review rules",
            "Share of measurable opportunity captured. Each row changes one input and recomputes the eligible population and outcomes.")
        data={(r["scenario"],r["comparison_mode"],r["strategy"]):r["capture_rate"] for r in scenarios if r["review_month"]=="All"}
        order=list(dict.fromkeys(k[0] for k in data))
        labels=["Baseline","Lookback 28 days","Lookback 84 days","Min. invoices 5","Min. invoices 20",
                "Min. customers 5","Min. customers 10","5 review slots","20 review slots","Recent 7 days","Recent 28 days"]
        cmap=LinearSegmentedColormap.from_list("teal",["#F1F5F7","#9BD6C7","#00554F"])
        for j,mode in enumerate(MODES):
            ax=fig.add_axes([.218+.376*j,.207,.346,.49])
            arr=np.array([[data[s,mode,k] for k in METHODS] for s in order],dtype=float)
            ax.imshow(arr,vmin=0,vmax=1,cmap=cmap,aspect="auto")
            ax.set_xticks(range(4),["Pricing","Discount","Revenue","Random"],fontsize=10)
            ax.xaxis.tick_top()
            ax.tick_params(length=0,pad=5)
            ax.set_yticks(range(len(order)),labels if j==0 else [""]*len(order),fontsize=10)
            ax.set_title(LABELS[j],size=12,weight="bold",color=NAVY,pad=12)
            for (i,k),v in np.ndenumerate(arr):
                ax.text(k,i,f"{v:.1%}" if np.isfinite(v) else "n/a",color="white" if v>.63 else NAVY,ha="center",va="center",fontsize=9.5)
        def difference(case):
            pair={r["strategy"]:r["captured_gbp"] for r in scenarios if r["scenario"]==case and r["comparison_mode"]==MODES[1] and r["review_month"]=="All"}
            return pair["pricing"]-pair["discount"]
        finish(fig,"05_sensitivity",f"Equal workloads, pricing minus discount: £{difference('monthly_review_capacity=5'):+.2f} with five slots and £{difference('lookback_days=84'):+.2f} with 84 days.",
               "Baseline uses 56 days, 10 invoices, 3 customers, 10 slots and a 14-day recent window. Random values are simulation means.")
