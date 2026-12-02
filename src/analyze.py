"""Olist analytics pipeline: RFM, cohort retention and Power BI exports."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"; OUT=ROOT/"reports"; FIG=OUT/"figures"; BI=ROOT/"powerbi"/"data"
for folder in (OUT,FIG,BI): folder.mkdir(parents=True,exist_ok=True)

def load(name):
    path=DATA/name
    if not path.exists(): raise FileNotFoundError(f"Place {name} in data/ (download the Olist dataset from Kaggle).")
    return pd.read_csv(path)

def main():
    orders=load("olist_orders_dataset.csv"); items=load("olist_order_items_dataset.csv")
    customers=load("olist_customers_dataset.csv"); products=load("olist_products_dataset.csv")
    translation=load("product_category_name_translation.csv")
    for col in ["order_purchase_timestamp","order_delivered_customer_date","order_estimated_delivery_date"]:
        orders[col]=pd.to_datetime(orders[col],errors="coerce")
    item_order=items.groupby("order_id",as_index=False).agg(item_revenue=("price","sum"),freight_value=("freight_value","sum"),item_count=("order_item_id","count"))
    base=orders.merge(item_order,on="order_id",how="left").merge(customers[["customer_id","customer_unique_id","customer_state","customer_city"]],on="customer_id",how="left")
    base[["item_revenue","freight_value","item_count"]]=base[["item_revenue","freight_value","item_count"]].fillna(0)
    base["purchase_month"]=base.order_purchase_timestamp.dt.to_period("M").astype("string")
    base["delivery_days"]=(base.order_delivered_customer_date-base.order_purchase_timestamp).dt.total_seconds()/86400
    valid=base.order_delivered_customer_date.notna() & base.order_estimated_delivery_date.notna()
    base["delivery_status"]=np.select([~valid,base.order_delivered_customer_date>base.order_estimated_delivery_date],["Unknown","Late"],default="On time or early")
    base.groupby("purchase_month",dropna=True,as_index=False).agg(order_count=("order_id","nunique"),item_revenue=("item_revenue","sum"),unique_customers=("customer_unique_id","nunique")).to_csv(OUT/"monthly_trends.csv",index=False)
    cat=items.merge(products[["product_id","product_category_name"]],on="product_id",how="left").merge(translation,on="product_category_name",how="left")
    cat["category"]=cat.product_category_name_english.fillna(cat.product_category_name).fillna("Unknown")
    cat.groupby("category",as_index=False).agg(item_revenue=("price","sum"),units_sold=("order_item_id","count")).sort_values("item_revenue",ascending=False).to_csv(OUT/"category_sales.csv",index=False)
    # RFM uses customer_unique_id and item revenue, excluding freight.
    p=base.dropna(subset=["customer_unique_id","order_purchase_timestamp"]).copy()
    snapshot=p.order_purchase_timestamp.max().normalize()+pd.Timedelta(days=1)
    rfm=p.groupby("customer_unique_id").agg(last_purchase=("order_purchase_timestamp","max"),frequency=("order_id","nunique"),monetary=("item_revenue","sum")).reset_index()
    rfm["recency_days"]=(snapshot-rfm.last_purchase).dt.days
    rfm["R_score"]=pd.qcut(rfm.recency_days.rank(method="first"),5,labels=[5,4,3,2,1]).astype(int)
    rfm["F_score"]=pd.qcut(rfm.frequency.rank(method="first"),5,labels=[1,2,3,4,5]).astype(int)
    rfm["M_score"]=pd.qcut(rfm.monetary.rank(method="first"),5,labels=[1,2,3,4,5]).astype(int)
    rfm["RFM_score"]=rfm[["R_score","F_score","M_score"]].astype(str).agg("".join,axis=1)
    rfm["segment"]=np.select([(rfm.R_score>=4)&(rfm.F_score>=4)&(rfm.M_score>=4),rfm.F_score>=4,rfm.R_score<=2,(rfm.R_score>=3)&(rfm.F_score>=2)],["Champions","Loyal customers","At risk","Potential loyalists"],default="Others")
    rfm.to_csv(OUT/"rfm_customer_segments.csv",index=False)
    rfm.groupby("segment",as_index=False).agg(customers=("customer_unique_id","count"),avg_monetary=("monetary","mean"),avg_frequency=("frequency","mean")).to_csv(OUT/"rfm_segment_summary.csv",index=False)
    # Cohort retention by first observed purchase month.
    p["order_month"]=p.order_purchase_timestamp.dt.to_period("M")
    first=p.groupby("customer_unique_id").order_month.min().rename("cohort_month")
    p=p.join(first,on="customer_unique_id")
    p["cohort_index"]=(p.order_month-p.cohort_month).apply(lambda x:x.n+1)
    cohort=p.groupby(["cohort_month","cohort_index"]).customer_unique_id.nunique().reset_index(name="active_customers")
    cohort["cohort_size"]=cohort.groupby("cohort_month").active_customers.transform("first")
    cohort["retention_rate"]=cohort.active_customers/cohort.cohort_size
    cohort["cohort_month"]=cohort.cohort_month.astype(str)
    cohort.to_csv(OUT/"cohort_retention.csv",index=False)
    # Power BI-ready fact and dimensions.
    customers[["customer_id","customer_unique_id","customer_city","customer_state"]].drop_duplicates("customer_id").to_csv(BI/"dim_customers.csv",index=False)
    dates=pd.DataFrame({"date":pd.date_range(base.order_purchase_timestamp.min().date(),base.order_purchase_timestamp.max().date(),freq="D")})
    dates["year"]=dates.date.dt.year; dates["quarter"]=dates.date.dt.quarter; dates["month_number"]=dates.date.dt.month; dates["month_name"]=dates.date.dt.strftime("%B"); dates["year_month"]=dates.date.dt.to_period("M").astype(str)
    dates.to_csv(BI/"dim_date.csv",index=False)
    base[["order_id","customer_id","order_purchase_timestamp","order_status","item_revenue","freight_value","item_count","delivery_days","delivery_status"]].to_csv(BI/"fact_orders.csv",index=False)
    delivered=base[base.order_status.eq("delivered")]
    summary={"orders":int(base.order_id.nunique()),"unique_customers":int(base.customer_unique_id.nunique()),"item_revenue_brl":round(float(base.item_revenue.sum()),2),"freight_brl":round(float(base.freight_value.sum()),2),"average_delivery_days":round(float(delivered.delivery_days.mean()),2),"late_delivery_rate":round(float((delivered.loc[valid.loc[delivered.index],"delivery_status"]=="Late").mean()),4),"rfm_customers":int(len(rfm)),"cohort_months":int(p.cohort_month.nunique())}
    (OUT/"summary_metrics.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    ax=rfm.segment.value_counts().plot(kind="bar",figsize=(9,5),title="Customer Segments (RFM)"); ax.set_xlabel("Segment"); ax.set_ylabel("Customers"); plt.tight_layout(); plt.savefig(FIG/"rfm_segments.png",dpi=180); plt.close()
    pivot=cohort.pivot(index="cohort_month",columns="cohort_index",values="retention_rate")
    fig,ax=plt.subplots(figsize=(12,7)); im=ax.imshow(pivot.values,aspect="auto",vmin=0,vmax=1,cmap="Blues"); ax.set_title("Customer Cohort Retention"); ax.set_xlabel("Months Since First Purchase"); ax.set_ylabel("Cohort Month"); ax.set_xticks(range(len(pivot.columns)),pivot.columns); ax.set_yticks(range(len(pivot.index)),pivot.index); fig.colorbar(im,ax=ax,label="Retention rate"); fig.tight_layout(); fig.savefig(FIG/"cohort_retention_heatmap.png",dpi=180); plt.close(fig)
    print(json.dumps(summary,indent=2)); print("Analysis complete.")
if __name__=="__main__": main()
