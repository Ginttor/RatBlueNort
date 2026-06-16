import os
import shutil
import json
from datetime import datetime

###
def mnal():  #manejo de almasenes
    x=0;global tlo
    while x<len(tlo["rg"]["reuv"]):
        print(x,tlo["rg"]["reuv"][x])
        x+=1
    print("\t|modificar ruta [#]\n\t|agregar ruta[//]")
    e=input("Elige >: ")
    if e.count("/")>0:
        ap=True;cp=""
        for i in tlo["rg"]["reuv"]:
            if e==i.split(":")[0]:ap=False;cp=i;break
        if ap:tlo["rg"]["reuv"].append(e+":")
        else:print("la ruta existe",i)
    else:
        print("ruta a modificar =>",tlo["rg"]["reuv"][int(e)])
        nw=input("reformar marcas de formato (x,y,z):> ")
        tlo["rg"]["reuv"][int(e)]=tlo["rg"]["reuv"][int(e)].split(":")[0]+":"+nw
        print("ruta modificada =>",tlo["rg"]["reuv"][int(e)])
def peti(el):#petisiones
    p={}
    with open(tlo["rut"][el]+"/rbn.json", "r",encoding='utf-8') as file:
        p=json.load(file)
    print("Petisiones del contrato: ",p["pt"])
    com=input("ingresar [i], eliminar[e] >: ")
    lss=[
        ":reuv",
        ":enls:",
        ":tnd0",
        ":tnd1",
        ":tnd2",
        ":tnd3",
        ":tnd4",
        ":tnd5",
        ":tnd6",
        ":tnd7",
        ":tnd8",
        ":tnd9"
        ]
    lssp={
        ":reuv":"[0]- petision de reuvicasion de archibos",
        ":enls":"[1]- petision de enlazar archibos",
        ":tnd0":"[2]- petision de tienda #0 de archibos",
        ":tnd1":"[3]- petision de tienda #1 de archibos",
        ":tnd2":"[4]- petision de tienda #2 de archibos",
        ":tnd3":"[5]- petision de tienda #3 de archibos",
        ":tnd4":"[6]- petision de tienda #4 de archibos",
        ":tnd5":"[7]- petision de tienda #5 de archibos",
        ":tnd6":"[8]- petision de tienda #6 de archibos",
        ":tnd7":"[9]- petision de tienda #7 de archibos",
        ":tnd8":"[10]- petision de tienda #8 de archibos",
        ":tnd9":"[11]- petision de tienda #9 de archibos"
        }
    if com=="i":
        print("Ingresar petision:")
        if len(p["pt"])>0:
            for i in p["pt"]:
                for e in lssp:
                    if i.count(e)==0:print(lssp[e])
        else:
            for e in lssp:
                print(lssp[e])
    elif com=="e":
        print("Eliminar petision:")
        for i in p["pt"]:
            for e in lssp:
                if i.count(e)>0 and i.split(":")[0]==tlo["nm"]:print(lssp[e])
    e=int(input("Numero de petision >: "))
    if com=="i":
        col=""
        if lss[e].count(":")==2:
            x=0
            while x<len(tlo["rg"]["enls"]):
                print("archibo compartible","["+str(x)+"]",tlo["rg"]["enls"][x])
                x+=1
            col=input("Ponga los numeros que quiere ej[0,2,4,5] >: ")
            col=col.replace("[","").replace("[","")
        p["pt"].append(tlo["nm"]+lss[e]+col)
        with open(tlo["rut"][el]+"/rbn.json", "w",encoding='utf-8') as file:
            json.dump(p, file, indent=4, ensure_ascii=False)
def enls(o): #ejecuta la funsion de enlasar de archibos
    with open(o+"/rbn.json", "r",encoding='utf-8') as file:
        p=json.load(file)
    for i in p["pt"]:
        if i.count(":enls:")>0:
            l=os.listdir(o)
            for g in i.split(":")[2].split(","):
                est=""
                for e in l:
                    if e==tlo["rg"]["enls"][int(g)].split("/")[len(tlo["rg"]["enls"][int(g)].split("/"))-1]:est=e;break
                if est!="":
                    orn="";cst=""
                    if os.path.exists(tlo["rg"]["enls"][int(g)]):orn=datetime.fromtimestamp(os.path.getmtime(tlo["rg"]["enls"][int(g)]))
                    if os.path.exists(o+"/"+e)                  :cst=datetime.fromtimestamp(os.path.getmtime(o+"/"+e))
                    print(g,"-T::",e,"-",orn," >< ", cst)
                    if  orn!="" and cst!="" and orn>cst:
                        print("ORIGINAl")
                        shutil.copy(tlo["rg"]["enls"][int(g)], o+"/"+tlo["rg"]["enls"][int(g)].split("/")[len(tlo["rg"]["enls"][int(g)].split("/"))-1])
                    elif orn!="" and cst!="" and orn<cst:
                        print("SATELITE")
                        shutil.copy(o+"/"+tlo["rg"]["enls"][int(g)].split("/")[len(tlo["rg"]["enls"][int(g)].split("/"))-1], tlo["rg"]["enls"][int(g)])
                else:
                    shutil.copy(tlo["rg"]["enls"][int(g)], o+"/"+tlo["rg"]["enls"][int(g)].split("/")[len(tlo["rg"]["enls"][int(g)].split("/"))-1])
def reuv(o): #ejecuta la funsion de reuvicasion de archibos
    l=os.listdir(o)
    print(l)
    for i in l:
        for e in tlo["rg"]["reuv"]:
            for a in e.split(":")[1].split(","):
                if i.count("."+a)>0:
                    print("!!--:",o+"/"+i,e.split(":")[0]+"/"+i)
                    shutil.move(o+"/"+i,e.split(":")[0]+"/"+i)
                    print("-Archibo ",i," reuvicado")
def rata():  #busca y ejecuta los contratos
    for i in tlo["rut"]:
        if os.path.exists(i):
            if not os.path.exists(i+"/rbn.json"):
                with open(i+"/rbn.json", "w",encoding='utf-8') as file:
                    mm="""{
                        "ps":["""+'"'+tlo["nm"]+'"'+"""],
                        "pt":[]
                    }"""
                    file.write(mm)
            with open(i+"/rbn.json", "r",encoding='utf-8') as file:
                p=json.load(file)
            for e in p["pt"]:
                if e.split(":")[0]==tlo["nm"]:
                    for a in tlo["rg"]:
                        if a==e.split(":")[1]:
                            if a=="reuv":reuv(i)
                            if a=="enls":enls(i)
def newt():  #nueba direccion
    com=input("Cual es la nueba ruta >: ")
    global tlo
    if com.count(".")==0:
        ap=True
        if len(tlo["rut"])>0:
            for i in tlo["rut"]:
                if com==i:ap=False
        if ap:tlo["rut"].append(com)
        with open(com+"/rbn.json", "w",encoding='utf-8') as file:
            mm="""{
                "ps":["""+'"'+tlo["nm"]+'"'+"""],
                "pt":[]
            }"""
            file.write(mm)
        print(tlo)
    else:
        ap=True
        if len(tlo["rg"]["enls"])>0:
            for i in tlo["rg"]["enls"]:
                if com==i:ap=False
        if ap:tlo["rg"]["enls"].append(com)
def vict():  #visualizar contratos
    x=0
    while x < len(tlo["rut"]):
        print(str(x)+"- ",tlo["rut"][x])
        x+=1
    return ""
p="u";rt="0";itf={}
if  os.path.exists("ctt"):
    ctt=os.listdir("ctt")
else:
    os.mkdir("ctt")
if  os.path.exists("tlo.json"):
    with open("tlo.json", "r",encoding='utf-8') as file:
        tlo=json.load(file)
    print(tlo)
else:
    with open("tlo.json", "w",encoding='utf-8') as file:
        tlo={
            "nm":"Rata Azul del Nore",
            "rut":[],
            "rg":{
                "reuv": [],
                "enls": []
                }
        }
        json.dump(tlo, file, indent=4, ensure_ascii=False)

def intf():
    global itf
    itf={
        "u":"""
    {}
    [x]RBN-USMEADOR
    +--------<"""+rt+""">
    |[.!k!c]
    +--------
    |usmear     [u/0]
    |
    |
    """,
        "k":"""
    [x]RBN-CONTRATOS
    +--------
    |[u!.!c]
    +--------
    |{...}
    |petisiones [p]
    |poner ruta [r]
    |destinos   [w]
    """,
        "c":"""
    {}
    [x]RBN-CHAT
    +--------
    |[u!k!.]
    +--------
    |{...}
    |[m]:memsajear
    |[e]:editar
    |
    {}
    """
    }
intf();rp="u";com=""
while com!="x":
    print("\n#=======================================================================#\n")
    if p=="k":
        vict()
    print(itf[p])
    print("#================")
    com=input("Elije >: ")
    if   com=="u":p="u"
    elif com=="k":p="k"
    elif com=="c":p="c"
    if p=="u":
        if   com=="u":rt="1"
        elif com=="0":rt="0"
    elif p=="k":
        if   com=="r":newt()
        elif com=="p":
            e=int(input("Cual numero de contrato eliges >: "))
            peti(e)
        elif com=="w":
            mnal()
    elif p=="c":
        pass
    if rt=="1":rata()
    intf()
    with open("tlo.json", "w",encoding='utf-8') as file:
        json.dump(tlo, file, indent=4, ensure_ascii=False)
    
