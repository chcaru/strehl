"""Every arm of the later batches, kept together (arms.json is what forms.py reads)."""
import json
K=lambda l1,h0=.6:{"0":[[2,h0,16]],"1":l1,"2":[[3,.5,16]],"3":[[4,.5,16]]}
A={}
b=dict(tol=.1,cum=True,dark=100,ped=20,dead=.3,gate=[4,8],diff=[1,"all",4])
k2=K([[2,.6,16],[3,.2,16]])
A|={"F1":b|{"keys":K([[2,.6,16]])},"F2":b|{"keys":k2},"F3":b|{"keys":k2,"dead":.2},"F4":b|{"keys":K([[2,.6,16]]),"diff":[1,"all",8]},"F5":b|{"keys":K([[2,.6,16],[3,.2,16]],.8)},"F6":b|{"keys":k2,"cum":False},"F7":b|{"keys":K([[3,.35,16]])}}
h=b|{"keys":k2}
A|={"H1":h|{"own":True},"H2":h|{"deep":2},"H3":h|{"own":True,"deep":2},"H4":h|{"own":True,"tol":.2},"H5":h|{"own":True,"dead":.2},"H6":h|{"own":True,"deep":3}}
j=h|{"deep":2}
A|={"J1":j|{"relief":[.1,.4]},"J2":j|{"relief":[0,.3]},"J3":j|{"relief":[.2,.5]},"J4":j|{"relief":[0,.15]},"J5":j|{"relief":[0,.15],"keys":K([[2,.6,16],[3,.15,16]])},"J6":j|{"cum":False,"dead":.2,"keys":K([[2,.7,16],[3,.25,16]])}}
t=j|{"relief":[0,.3]}
A|={"T1":t|{"ref":"today"},"T2":t|{"ref":"today","dead":.4},"T3":t|{"ref":"today","dead":.5},"T4":t|{"ref":"min","dead":.5},"T5":t|{"ref":"min","dead":.9},"T6":t|{"ref":"today","dead":.4,"deep":5},"J2p":t|{"shift":24}}
u=t|{"rk":2}
A|={"U1":u,"U2":u|{"relief":[.1,.4]},"U3":u|{"ref":"today","dead":.5},"U4":u|{"ref":"today","dead":.4},"U5":u|{"ref":"min","dead":.9},"U6":u|{"ref":"min","dead":1.1},"U7":u|{"rk":1}}
v=A["U1"]
A|={"U1p":v|{"shift":24},"V1":v|{"tol":.15},"V2":v|{"dead":.2},"V3":v|{"dead":.4},"V4":v|{"ped":10},"V5":v|{"ped":40},"V6":v|{"keys":K([[2,.5,16],[3,.15,16]],.5)},"V7":v|{"keys":K([[2,.7,16],[3,.25,16]],.7)},"V8":v|{"gate":[3,6]},"V9":v|{"gate":[6,12]}}
A|={"N1":v|{"keys":{"0":[],"1":[],"2":[],"3":[]}},"N2":v|{"tol":None},"N3":v|{"relief":None},"N4":v|{"diff":None},"N5":v|{"avg":"none"},"N6":v|{"floor":1e-37},"N7":v|{"floor":1e-10},"N8":v|{"fine":3}}
z=v|{"letin":1e-3}
A|={"Z1":z,"Z3":z|{"ref":"today","dead":.5}}|{f"Z1{i}":(A[f"V{i}"]|{"letin":1e-3}) for i in range(1,8)}
y=A["V7"]|{"letin":1e-3}; ks=lambda a,b:{"0":[[2,a,16]],"1":[[2,a,16],[3,b,16]],"2":[[3,.5,16]],"3":[[4,.5,16]]}
A|={"Y0":y,"Y3":y|{"ref":"today","dead":.5},"YA":y|{"tol":.15},"YB":y|{"dead":.2},"YC":y|{"dead":.4},"YD":y|{"ped":10},"YE":y|{"ped":40},"YF":y|{"keys":ks(.8,.3)},"YN":y|{"letin":None,"floor":1e-30}}
A|={"Yp":y|{"shift":24}}
json.dump(A,open('arms.json','w'),indent=1)
