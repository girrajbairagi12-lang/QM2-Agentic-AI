"""RouteWise Streamlit application."""
import csv,hashlib,io
import plotly.graph_objects as go
import streamlit as st
from core.parser import parse_vrp
from core.solver import solve
from core.validator import validate_solution

st.set_page_config(page_title="RouteWise",page_icon="🚚",layout="wide")
st.markdown("<style>.stApp{background:#f4f7fb}.block-container{max-width:1500px;padding-top:1.2rem}[data-testid=stMetric]{background:white;border:1px solid #e4eaf1;padding:16px;border-radius:12px}</style>",unsafe_allow_html=True)
st.title("🚚 RouteWise")
st.caption("Intelligent Vehicle Routing System · EUC_2D CVRP")
with st.sidebar:
    st.header("Optimization control")
    upload=st.file_uploader("Upload .vrp",type=None)
    time_limit=st.slider("Time limit (seconds)",1,30,30)
    seed=st.number_input("Random seed",0,value=42)
    run=st.button("Optimize benchmark",type="primary",width="stretch")
if upload is None:
    st.info("Upload a standard CVRP .vrp file to begin.");st.stop()
try:
    data=upload.getvalue();signature=hashlib.sha256(data).hexdigest()
    if st.session_state.get("signature")!=signature:
        st.session_state["signature"]=signature;st.session_state.pop("benchmark",None);st.session_state.pop("scenario",None)
    instance=parse_vrp(data,upload.name)
except Exception as exc:
    st.error(f"Could not parse instance: {exc}");st.stop()
cols=st.columns(5)
for c,label,value in zip(cols,["Name","Nodes","Customers","Depot","Capacity"],[instance.name,instance.dimension,len(instance.customers),instance.depot,instance.capacity]):c.metric(label,value)
if run:
    with st.spinner("Searching for a feasible plan…"):
        result=solve(instance,float(time_limit),int(seed))
        if result["feasible_found"]:
            result["validation"]=validate_solution(instance,result["routes"],result["distance"])
    st.session_state["benchmark"]=result
result=st.session_state.get("benchmark")
if result is None:
    st.info("Run the benchmark optimization to view results.");st.stop()
if not result["feasible_found"]:
    st.error(result["message"]);st.stop()
validation=result["validation"]
if not validation["feasible"]:
    st.error("Independent validation failed.");st.write(validation["errors"]);st.stop()
routes=result["routes"];loads=validation["route_loads"];distances=validation["route_distances"]
tabs=st.tabs(["Executive dashboard","Route visualization","Vehicle details","Performance analytics","Scenarios","Export"])
with tabs[0]:
    st.subheader("Verified feasible plan")
    k=st.columns(5)
    values=[f"{result['distance']:,.0f}",str(len(routes)),str(len(instance.customers)),f"{result['elapsed_s']:.2f}s","Verified"]
    for c,label,value in zip(k,["Total distance","Vehicles","Customers served","Optimization time","Feasibility"],values):c.metric(label,value)
    k2=st.columns(4)
    k2[0].metric("Best found at",f"{result['best_found_at_s']:.2f}s")
    k2[1].metric("Average route distance",f"{sum(distances)/len(distances):,.1f}")
    k2[2].metric("Total demand",str(sum(instance.demands[c] for c in instance.customers)))
    k2[3].metric("Average capacity use",f"{sum(loads)/(len(loads)*result['capacity'])*100:.1f}%")
    st.success(result["message"])
with tabs[1]:
    st.subheader("Coordinate route view")
    st.caption("Euclidean benchmark coordinates; not geographic coordinates.")
    selected=st.multiselect("Show vehicles",list(range(1,len(routes)+1)),default=list(range(1,len(routes)+1)))
    fig=go.Figure();palette=["#0b6e99","#d97706","#16866b","#8346a5","#c23b52","#5470c6"]
    vehicle_by={n:i+1 for i,r in enumerate(routes) for n in r[1:-1]}
    for vi,r in enumerate(routes,1):
        if vi not in selected:continue
        points=[instance.depot]+r[1:-1]+[instance.depot];xs=[instance.coordinates[n][0] for n in points];ys=[instance.coordinates[n][1] for n in points];color=palette[(vi-1)%len(palette)]
        fig.add_trace(go.Scatter(x=xs,y=ys,mode="lines+markers",name=f"Vehicle {vi}",line={"color":color},marker={"size":7},customdata=[[n,instance.demands[n],vi] for n in points],hovertemplate="Vehicle %{customdata[2]} · node %{customdata[0]} · demand %{customdata[1]}<extra></extra>"))
        for edge in range(len(points)-1):
            x0,y0=xs[edge],ys[edge];x1,y1=xs[edge+1],ys[edge+1]
            fig.add_annotation(x=0.72*x1+0.28*x0,y=0.72*y1+0.28*y0,ax=0.48*x1+0.52*x0,ay=0.48*y1+0.52*y0,arrowhead=2,arrowsize=.7,arrowwidth=1,arrowcolor=color,xref="x",yref="y",axref="x",ayref="y",showarrow=True,text="")
    cx=[instance.coordinates[n][0] for n in instance.customers];cy=[instance.coordinates[n][1] for n in instance.customers]
    fig.add_trace(go.Scatter(x=cx,y=cy,mode="markers",name="Customers",marker={"size":6,"color":"#334155"},customdata=[[n,instance.demands[n],vehicle_by[n]] for n in instance.customers],hovertemplate="Customer %{customdata[0]}<br>Demand %{customdata[1]}<br>Vehicle %{customdata[2]}<extra></extra>"))
    dx,dy=instance.coordinates[instance.depot];fig.add_trace(go.Scatter(x=[dx],y=[dy],mode="markers+text",name="Depot",text=[f"Depot {instance.depot}"],textposition="top center",marker={"symbol":"star","size":18,"color":"#e63946"}))
    fig.update_layout(height=620,template="plotly_white",xaxis_title="X coordinate",yaxis_title="Y coordinate",uirevision="map")
    st.plotly_chart(fig,width="stretch")
with tabs[2]:
    rows=[]
    for i,r in enumerate(routes):
        rows.append({"Vehicle":i+1,"Customer sequence":" → ".join(map(str,r[1:-1])),"Stops":len(r)-2,"Load":loads[i],"Capacity":result["capacity"],"Remaining":result["capacity"]-loads[i],"Utilization %":round(100*loads[i]/result["capacity"],1),"Distance":distances[i]})
    st.dataframe(rows,width="stretch",hide_index=True)
    if rows:
        choice=st.selectbox("Inspect vehicle",[r["Vehicle"] for r in rows]);st.write(" → ".join(map(str,routes[choice-1])))
with tabs[3]:
    fig=go.Figure(go.Bar(x=["Initial","Improved"],y=[result["initial_distance"],result["distance"]],marker_color=["#94a3b8","#0b6e99"]));fig.update_layout(title="Initial versus improved distance",template="plotly_white")
    st.plotly_chart(fig,width="stretch")
    a,b=st.columns(2)
    a.plotly_chart(go.Figure(go.Bar(x=list(range(1,len(routes)+1)),y=distances)).update_layout(title="Route distance by vehicle"),width="stretch")
    b.plotly_chart(go.Figure(go.Histogram(x=[100*l/result["capacity"] for l in loads],nbinsx=12)).update_layout(title="Vehicle capacity utilization"),width="stretch")
    c,d=st.columns(2)
    c.plotly_chart(go.Figure(go.Histogram(x=[instance.demands[n] for n in instance.customers],nbinsx=16)).update_layout(title="Demand distribution"),width="stretch")
    d.plotly_chart(go.Figure(go.Bar(x=list(range(1,len(routes)+1)),y=[len(r)-2 for r in routes])).update_layout(title="Customers per vehicle"),width="stretch")
    st.caption(f"Recorded improvements: {len(result['history'])}; no simulated progress values are shown.")
with tabs[4]:
    st.subheader("Scenario analysis")
    sc1,sc2,sc3=st.columns(3);capacity=sc1.number_input("Scenario capacity",1,value=instance.capacity);fleet=sc2.number_input("Fleet limit (0 unlimited)",0,value=0);scenario_seed=sc3.number_input("Scenario seed",0,value=int(seed)+1)
    scenario_time=st.slider("Scenario time limit",1,30,10)
    if st.button("Run fresh scenario"):
        with st.spinner("Running scenario…"):
            scen=solve(instance,float(scenario_time),int(scenario_seed),int(capacity),int(fleet) or None)
            if scen["feasible_found"]:scen["validation"]=validate_solution(instance,scen["routes"],scen["distance"],capacity=scen["capacity"],max_vehicles=scen["max_vehicles"])
        st.session_state["scenario"]=scen
    scen=st.session_state.get("scenario")
    if scen:
        if scen["feasible_found"] and scen["validation"]["feasible"]:
            st.success(f"Verified scenario: {scen['distance']:,} distance · {len(scen['routes'])} vehicles")
            st.write(f"Distance change from benchmark: {scen['distance']-result['distance']:+,}")
        elif scen["feasible_found"]:st.error("Scenario failed independent validation");st.write(scen["validation"]["errors"])
        else:st.warning(scen["message"])
with tabs[5]:
    def csv_bytes(rows):
        s=io.StringIO()
        if rows:
            w=csv.DictWriter(s,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        return s.getvalue().encode()
    complete=[{"vehicle":i+1,"stop_order":p,"node_id":n,"demand":instance.demands[n]} for i,r in enumerate(routes) for p,n in enumerate(r)]
    assignments=[{"customer_id":n,"vehicle":i+1,"demand":instance.demands[n]} for i,r in enumerate(routes) for n in r[1:-1]]
    vehicle=[{"vehicle":i+1,"sequence":" ".join(map(str,r[1:-1])),"load":loads[i],"capacity":result["capacity"],"distance":distances[i]} for i,r in enumerate(routes)]
    summary=[{"instance":instance.name,"algorithm":result["algorithm"],"seed":result["seed"],"capacity":result["capacity"],"distance":result["distance"],"vehicles":len(routes),"runtime_s":result["elapsed_s"],"best_found_at_s":result["best_found_at_s"],"feasible":validation["feasible"]}]
    for label,data,name in [("Complete solution",complete,"solution.csv"),("Vehicle routes",vehicle,"vehicle_routes.csv"),("Customer assignments",assignments,"customer_assignments.csv"),("Benchmark summary",summary,"benchmark_summary.csv")]:
        st.download_button(f"Download {label}",csv_bytes(data),name,"text/csv",key=name)
