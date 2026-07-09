from math import cos, sin, pi,sqrt,acos, tan, radians, degrees
import numpy as np
import getpass
import csv

#load abaqus modules
from abaqus import *
from abaqusConstants import *
backwardCompatibility.setValues(includeDeprecated=True, reportDeprecated=False)
from part import *
from material import *
from section import *
from assembly import *
from step import *
from interaction import *
from load import *
import mesh
from job import *
from sketch import *
from visualization import *
from connectorBehavior import *
import regionToolset
import operator
import sys

mName = 'quarter_dome_l_0-1'
# Location of the simulation file
mPath = 'D:/projects/lithography/deployment'
           
mP = dict()
# Material variables   
mP['name']    = 'PI'    # Young's modulus
mP['E']       = 8200    # Young's modulus [MPa]
mP['rho']     = 1.54e-9 # Density [tonnes/mm^3]
mP['nu']      = 0.34    # Poisson's ratio
mP['t']       = 0.006   # thickness of shell [mm]
mP['l']       = 1.35    # radius [mm]
mP['mSize']   = mP['l']/100.   # mesh size
mP['prtb']    = 0.05   # load perturbation 

wireCoord = np.loadtxt(mPath+'/'+mName+'/'+mName+'_wireCoord.csv',delimiter=',', dtype=float)
wireElem = np.loadtxt(mPath+'/'+mName+'/'+mName+'_wireElem.csv',delimiter=',', dtype=int)
wireExp = np.loadtxt(mPath+'/'+mName+'/'+mName+'_wireExp.csv',delimiter=',', dtype=float)

stepName = ['Initial','Step-prtb','Step-deployment','Step-relaxation']

os.chdir(mPath+'/'+mName)

session.journalOptions.setValues(replayGeometry=COORDINATE, recoverGeometry=COORDINATE)

# Create an abaqus model object
Mdb()

# Rename it and refer to it as m
mdb.models.changeKey(fromName='Model-1', toName=mName)
m=mdb.models[mName]

step = mdb.openStep(mPath+'/'+mName+'/'+mName+'_cut.stp', scaleFromFile=OFF)
m.PartFromGeometryFile(name=mName, 
    geometryFile=step, combine=False, retainBoundary=True, 
    mergeSolidRegions=True, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    
p = m.parts[mName]
m.Material(name='MAT-'+mP['name'])
m.materials['MAT-'+mP['name']].Density(table=((mP['rho'], ), ))
m.materials['MAT-'+mP['name']].Elastic(table=((mP['E'], mP['nu']), ))

m.HomogeneousShellSection(name='SEC-'+mP['name'], 
    preIntegrate=OFF, material='MAT-'+mP['name'], thicknessType=UNIFORM, 
    thickness=mP['t'], thicknessField='', nodalThicknessField='', 
    idealization=NO_IDEALIZATION, poissonDefinition=DEFAULT, 
    thicknessModulus=None, temperature=GRADIENT, useDensity=OFF, 
    integrationRule=SIMPSON, numIntPts=5)
    
f = p.faces
region = regionToolset.Region(faces=f)
   
p.SectionAssignment(region=region, sectionName='SEC-'+mP['name'], offset=0.0, offsetType=MIDDLE_SURFACE, offsetField='', thicknessAssignment=FROM_SECTION)

p.seedPart(size=mP['mSize'], deviationFactor=0.02, minSizeFactor=0.1)
p.generateMesh()
elemType1 = mesh.ElemType(elemCode=S4R, elemLibrary=STANDARD, 
    secondOrderAccuracy=OFF, hourglassControl=DEFAULT)
elemType2 = mesh.ElemType(elemCode=S3, elemLibrary=STANDARD)
pickedRegions =(f, )
p.setElementType(regions=pickedRegions, elemTypes=(elemType1, elemType2))

a = m.rootAssembly
a.DatumCsysByDefault(CARTESIAN)
a.Instance(name='INST-'+mName, part=p, dependent=ON)
m.StaticStep(name=stepName[1], previous=stepName[0], maxNumInc=10000, initialInc=0.1, minInc=1e-36, nlgeom=ON)
m.StaticStep(name=stepName[2], previous=stepName[1], maxNumInc=10000, initialInc=0.01, minInc=1e-36, nlgeom=ON)
m.StaticStep(name=stepName[3], previous=stepName[2], maxNumInc=10000, initialInc=0.01, minInc=1e-36, nlgeom=ON)

m.steps[stepName[2]].control.setValues(allowPropagation=OFF, resetDefaultValues=OFF, timeIncrementation=(4.0, 8.0, 9.0, 16.0, 10.0, 4.0, 12.0, 10.0, 6.0, 3.0, 10.0))

m.ConnectorSection(name='ConnSect-Wire', translationalType=AXIAL)

wireMidPt = []
def mPoint(p0,p1):
    return (p0+p1)/2.

vt = a.instances['INST-'+mName].vertices

for wE in wireElem:
    p0 = wireCoord[wE[0]]
    p1 = wireCoord[wE[1]]
    wireMidPt.append(mPoint(p0,p1))
    a.WirePolyLine(points=((vt.findAt(coordinates=p0), vt.findAt(coordinates=p1)), ), mergeType=IMPRINT, meshable=OFF)
        
ed = a.edges
for i, midPti in enumerate(wireMidPt):
    edges = ed.findAt((midPti, ))
    region=regionToolset.Region(edges=edges)
    csa = a.SectionAssignment(sectionName='ConnSect-Wire', region=region)

    m.ConnDisplacementBC(name='BC-wire-'+str(i), createStepName=stepName[2], region=region, u1=wireExp[i]*1.2, u2=UNSET, u3=UNSET, ur1=UNSET, ur2=UNSET, ur3=UNSET, amplitude=UNSET, fixed=OFF, distributionType=UNIFORM)

    m.boundaryConditions['BC-wire-'+str(i)].deactivate(stepName[3])
vC = vt.findAt(((0.0, 0.0, 0.0), ))
region = regionToolset.Region(vertices=vC)
m.ConcentratedForce(name='Load-prtb', 
    createStepName=stepName[1], region=region, cf3=mP['prtb'] , 
    distributionType=UNIFORM, field='', localCsys=None)

m.DisplacementBC(name='BC-XY', 
    createStepName=stepName[1], region=region, u1=0.0, u2=0.0, u3=UNSET, 
    ur1=UNSET, ur2=UNSET, ur3=0.0, amplitude=UNSET, fixed=OFF, 
    distributionType=UNIFORM, fieldName='', localCsys=None)

vZ = vt.findAt(((-mP['l'], 0.0, 0.0), ), ((mP['l'], 0.0, 0.0), 
        ), ((0.0, -mP['l'], 0.0), ), ((0.0, mP['l'], 0.0), ))
        
region = regionToolset.Region(vertices=vZ)
m.DisplacementBC(name='BC-z', 
    createStepName=stepName[1], region=region, u1=UNSET, u2=UNSET, u3=0.0, 
    ur1=0.0, ur2=0.0, ur3=UNSET, amplitude=UNSET, fixed=OFF, 
    distributionType=UNIFORM, fieldName='', localCsys=None)

m.loads['Load-prtb'].deactivate(stepName[2])

mdb.Job(name='Job-'+mName+'_cut', model=mName, description='', 
        type=ANALYSIS, atTime=None, waitMinutes=0, waitHours=0, queue=None, 
        memory=90, memoryUnits=PERCENTAGE, getMemoryFromAnalysis=True, 
        explicitPrecision=SINGLE, nodalOutputPrecision=SINGLE, echoPrint=OFF, 
        modelPrint=OFF, contactPrint=OFF, historyPrint=OFF, userSubroutine='', 
        scratch='', resultsFormat=ODB, numThreadsPerMpiProcess=1, 
        multiprocessingMode=DEFAULT, numCpus=1, numGPUs=0)
        
mdb.saveAs(pathName=mPath+'/'+mName+'/'+mName+'_cut_relax.cae')