from rdkit import Chem
from rdkit.Chem import AllChem
import subprocess, sys, os

# NAD+ canonical SMILES (oxidised nicotinamide adenine dinucleotide)
NAD = "NC(=O)c1ccc[n+](c1)[C@@H]1O[C@H](COP([O-])(=O)OP([O-])(=O)OC[C@H]2O[C@H](O)[C@@H](O)[C@@H]2n2cnc3c(N)ncnc32)[C@@H](O)[C@H]1O"
m = Chem.MolFromSmiles(NAD)
if m is None: sys.exit("NAD SMILES failed to parse")
print("NAD heavy atoms:", m.GetNumHeavyAtoms(), "| formula:", Chem.rdMolDescriptors.CalcMolFormula(m))
m = Chem.AddHs(m)
ps = AllChem.ETKDGv3(); ps.randomSeed = 0xC0FFEE
if AllChem.EmbedMolecule(m, ps) != 0: sys.exit("embed failed")
AllChem.MMFFOptimizeMolecule(m, maxIters=500)
w = Chem.SDWriter("nad.sdf"); w.write(m); w.close()
print("wrote nad.sdf")
