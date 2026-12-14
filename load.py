import openpyxl, numpy as np, pandas as pd
U='/mnt/user-data/uploads/'
wb2=openpyxl.load_workbook(U+'Fatigue_test_results_data_2__1_.xlsx',data_only=True)
wb1=openpyxl.load_workbook(U+'Fatigue_test_results_data_1__1_.xlsx',data_only=True)
# print params (sheet1)
rows=list(wb1.active.iter_rows(min_row=3,values_only=True))
P=pd.DataFrame(rows,columns=['No','Pattern','Internal','Bottom','Top','Density','Walls','Layer','TopShell','Nozzle','FilDia','Fil_g','Fil_m','tmin','tsec','t_s','Bed','NozT'])
P['Pattern']=P.Pattern.str.strip()
# manuscript Table 3 (as printed)
T3=pd.DataFrame([
(1,'Hilbert',5.50,9.18,25978,'Failed'),(2,'ZigZag',5.50,9.18,11807,'Failed'),(3,'Honeycomb',5.87,9.80,25835,'Run-out'),
(4,'Lightning',6.23,10.40,14051,'Failed'),(5,'Adaptive Cubic',8.43,14.08,17389,'Failed'),(6,'3D Honeycomb',6.59,11.00,9406,'Failed'),
(7,'Line',7.33,12.24,6890,'Failed'),(8,'Concentric',6.23,10.40,20710,'Failed'),(9,'Rectilinear',5.50,9.18,54171,'Run-out'),
(10,'Cubic',6.23,10.40,34106,'Failed'),(11,'Triangles',4.77,7.96,43689,'Run-out'),(12,'Archimedean Chords',7.31,12.20,28199,'Failed'),
(13,'Support cubic',6.23,10.40,4372,'Failed'),(14,'Cross 3D',5.87,9.80,np.nan,'Failed'),(15,'Quarter Cubic',5.50,9.18,np.nan,'Failed'),
(16,'TPMS-D',5.87,9.80,8092,'Failed'),(17,'Cross-Zag',5.50,9.18,17954,'Failed'),(18,'Lateral Lattice',5.51,9.20,4711,'Failed'),
(19,'Lateral Honeycomb',5.33,8.90,np.nan,'Failed'),(20,'TPMS-FK',5.15,8.60,457,'Failed')],
columns=['No','Pattern','F_ms','S_ms','N_ms','Status_ms'])
# sheet map: pattern name -> sheet
sheetmap={'Hilbert':'Hilbert','ZigZag':'Zigzag','Honeycomb':'Honeycomb','Lightning':'Lightning','Adaptive Cubic':'Adaptive cubic','3D Honeycomb':'3D honeycomb','Line':'Line','Concentric':'Concentric','Rectilinear':'Rectilinear','Cubic':'Cubic','Triangles':'Triangles','Archimedean Chords':'Archimedean chords','Support cubic':'Support cubic','Cross 3D':'Cross 3D','Quarter Cubic':'Quarter cubic','TPMS-D':'TPMS-D','Cross-Zag':'Cross zag','Lateral Lattice':'Lateral lattice','Lateral Honeycomb':'Lateral honeycomb','TPMS-FK':'TPMS-FK'}
recs=[]
for pat,sh in sheetmap.items():
    ws=wb2[sh]; d={}
    for r in range(4,32):
        k=ws.cell(r,1).value
        if k: d[k]=ws.cell(r,2).value
    # column-E max from row 32 (what the MATLAB fallback does)
    col=[ws.cell(r,5).value for r in range(32,ws.max_row+1)]
    col=[c for c in col if isinstance(c,(int,float))]
    # last recorded cycle in cleaned data
    allE=[ws.cell(r,5).value for r in range(4,ws.max_row+1) if isinstance(ws.cell(r,5).value,(int,float))]
    st=d['Status']; ro=st.lower().startswith('run')
    N=d.get('Cycles reached (run-out)') if ro else d.get('Cycles to failure Nf')
    recs.append(dict(Pattern=pat,Sheet=sh,Status=('Run-out' if ro else 'Failed'),N=N,F0=d['Steady load F0 (N)'],S=d['Steady max bending stress (MPa)'],
        rate=d['Cycle rate (cycles/s, from counter)'],date=d['Date tested'],colour=d['Filament colour'],endby=d['End detected by'],
        matlabN=(max(col) if col else np.nan),lastE=max(allE),D_used=d['Neck diameter used for stress (mm)'],I=d['Second moment of area I (mm^4)'],l=d['Distance from load to neck l (mm)']))
W=pd.DataFrame(recs)
D=T3.merge(W,on='Pattern').merge(P[['No','Fil_g','Fil_m','t_s','Bed','NozT','Density','Walls','Layer','TopShell','Nozzle']],on='No')
D.to_pickle('D.pkl')
pd.set_option('display.width',250); pd.set_option('display.max_columns',50)
print(D[['No','Pattern','S_ms','S','F_ms','F0','N_ms','N','matlabN','lastE','Status_ms','Status','rate','date','colour','Bed']])
