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

gStep = 24
mName = 'QUARTER_DOME_L_0-1'

# Location of the simulation file
mPath = 'D:/projects/lithography/indentation'
      
pName = mName+'_G_'+str(gStep)

odbPath = 'D:/projects/lithography/deployment/quarter_dome_l_0-1-large-c/Job-quarter_dome_l_0-1_cut.odb'
 
mP = dict()
# Material variables   

# Material variables   
mP['name']    = 'PI'    # Young's modulus
mP['E']       = 8200    # Young's modulus [MPa]
mP['rho']     = 1.54e-9 # Density [tonnes/mm^3]
mP['nu']      = 0.34    # Poisson's ratio
mP['t']       = 0.006   # thickness of shell [mm]

stepName = ['Initial','Step-indentation','Step-unloading']

# Create an abaqus model object
Mdb()

# Rename it and refer to it as m
mdb.models.changeKey(fromName='Model-1', toName=pName)
m=mdb.models[pName]

os.chdir(mPath+'/'+pName)

session.journalOptions.setValues(replayGeometry=COORDINATE, recoverGeometry=COORDINATE)

session.openOdb(odbPath)
odb = session.odbs[odbPath]

pTemp = m.PartFromOdb(name=pName+'_TEMP', instance='INST-'+mName, odb=odb, shape=DEFORMED, step=1, frame=gStep)
odb.close()

p = m.Part(name=pName, objectToCopy=m.parts[pName+'_TEMP'], compressFeatureList=ON)
del m.parts[pName+'_TEMP']
        
        
#### Indenter ####
step = mdb.openStep(mPath+'/indenter.stp', scaleFromFile=OFF)
m.PartFromGeometryFile(name='indenter', geometryFile=step, combine=False, dimensionality=THREE_D, type=DEFORMABLE_BODY)
pIndenter = m.parts['indenter']

m.Material(name='MAT-Steel')
m.materials['MAT-Steel'].Density(table=((7.8e-09, ), ))
m.materials['MAT-Steel'].Elastic(table=((200000.0, 0.3), ))
m.HomogeneousSolidSection(name='SEC-Steel', material='MAT-Steel', thickness=None)
        
cIndenter = pIndenter.cells
cellsIndenter = cIndenter.findAt(((-0.0, -0.0, 1.0), ))
region = regionToolset.Region(cells=cellsIndenter)
pIndenter.SectionAssignment(region=region, sectionName='SEC-Steel', offset=0.0, offsetType=MIDDLE_SURFACE, offsetField='', thicknessAssignment=FROM_SECTION)

pickedRegions =(cellsIndenter, )

pIndenter.setMeshControls(regions=cellsIndenter, elemShape=TET, technique=FREE)
elemType1 = mesh.ElemType(elemCode=C3D20R)
elemType2 = mesh.ElemType(elemCode=C3D15)
elemType3 = mesh.ElemType(elemCode=C3D10)

pIndenter.setElementType(regions=pickedRegions, elemTypes=(elemType1, elemType2, elemType3))
pIndenter.seedPart(size=0.089, deviationFactor=0.1, minSizeFactor=0.1)
pIndenter.generateMesh()

############

m.Material(name='MAT-'+mP['name'])
m.materials['MAT-'+mP['name']].Density(table=((mP['rho'], ), ))
m.materials['MAT-'+mP['name']].Elastic(table=((mP['E'], mP['nu']), ))
    
m.HomogeneousShellSection(name='SEC-'+mP['name'], 
        preIntegrate=OFF, material='MAT-'+mP['name'], thicknessType=UNIFORM, thickness=mP['t'], thicknessField='', nodalThicknessField='', idealization=NO_IDEALIZATION, poissonDefinition=DEFAULT, thicknessModulus=None, temperature=GRADIENT, useDensity=OFF, integrationRule=SIMPSON, numIntPts=5)
    
e = p.elements
region = regionToolset.Region(elements=e)
p.SectionAssignment(region=region, sectionName='SEC-'+mP['name'], offset=0.0, offsetType=MIDDLE_SURFACE, offsetField='', thicknessAssignment=FROM_SECTION)

a = m.rootAssembly
a.DatumCsysByDefault(CARTESIAN)

a.Instance(name='INST-'+pName, part=p, dependent=ON)
a.Instance(name='INST-indenter', part=pIndenter, dependent=ON)

m.StaticStep(name=stepName[1], previous=stepName[0], timePeriod=1.0, maxNumInc=10000, initialInc=0.01, minInc=1e-36, maxInc=1.0, nlgeom=ON)

m.StaticStep(name=stepName[2], previous=stepName[1], timePeriod=1.0, maxNumInc=10000, initialInc=0.01, minInc=1e-36, maxInc=1.0, nlgeom=ON)

m.steps[stepName[1]].control.setValues(allowPropagation=OFF, resetDefaultValues=OFF, timeIncrementation=(4.0, 8.0, 9.0, 16.0, 10.0, 4.0, 12.0, 10.0, 6.0, 3.0, 10.0))

m.steps[stepName[2]].control.setValues(allowPropagation=OFF, resetDefaultValues=OFF, timeIncrementation=(4.0, 8.0, 9.0, 16.0, 10.0, 4.0, 12.0, 10.0, 6.0, 3.0, 10.0))

fIndenter = a.instances['INST-indenter'].faces
facesIndenter = fIndenter.findAt(((0.0, 0.0, 0.679338), ))
region = regionToolset.Region(faces=facesIndenter)
m.DisplacementBC(name='BC-Indentation',  createStepName='Step-indentation', region=region, u1=0.0, u2=0.0, u3=-0.5, ur1=UNSET, ur2=UNSET, ur3=UNSET, amplitude=UNSET, fixed=OFF,  distributionType=UNIFORM, fieldName='', localCsys=None)

m.boundaryConditions['BC-Indentation'].setValuesInStep(stepName=stepName[2], u3=0.0)

##### CONTACT####
m.ContactProperty('IntProp-Indentation')
m.interactionProperties['IntProp-Indentation'].NormalBehavior(pressureOverclosure=HARD, allowSeparation=ON, constraintEnforcementMethod=DEFAULT)
    
region1=regionToolset.Region(side1Faces=facesIndenter)

s1 = a.instances['INST-'+pName].elements
region2=regionToolset.Region(side2Elements=s1)
m.SurfaceToSurfaceContactStd(name='Int-Indentation', createStepName=stepName[0], main=region1, secondary=region2, sliding=FINITE, thickness=ON, interactionProperty='IntProp-Indentation', adjustMethod=NONE, initialClearance=OMIT, datumAxis=None, clearanceRegion=None)

mdb.Job(name='Job-Indentation-'+pName, model=pName, description='', type=ANALYSIS, atTime=None, waitMinutes=0, waitHours=0, queue=None, memory=90, memoryUnits=PERCENTAGE, getMemoryFromAnalysis=True, explicitPrecision=SINGLE, nodalOutputPrecision=SINGLE, echoPrint=OFF, modelPrint=OFF, contactPrint=OFF, historyPrint=OFF, userSubroutine='', scratch='', resultsFormat=ODB, numThreadsPerMpiProcess=1, multiprocessingMode=DEFAULT, numCpus=1, numGPUs=0)
        
        
mdb.saveAs(pathName=mPath+'/'+pName+'/'+pName+'.cae')