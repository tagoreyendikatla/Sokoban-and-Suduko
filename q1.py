""" 
sudoku_solver.py
 
Implement the function `solve_sudoku(grid: List[List[int]]) -> List[List[int]]` using a SAT solver from PySAT.
"""

from pysat.formula import CNF
from pysat.solvers import Solver
from typing import List

def solve_sudoku(grid: List[List[int]]) -> List[List[int]]:
    """Solves a Sudoku puzzle using a SAT solver. Input is a 2D grid with 0s for blanks."""

    # TODO: implement encoding and solving using PySAT
    cnf=CNF()
    #The following net of loops explain that every cell atleast should contain one number
    for row in range(1,10):
        for column in range(1,10):
            cnf.append([100*row + 10*column + x for x in range(1,10)])

    #The following net of loops explain that every cell should contain atmost one number
    for row in range(1,10):
        for column in range(1,10):
            for x in range(1,10):
                for y in range(x+1,10):
                    cnf.append([-(100*row + 10*column + x), -(100*row + 10*column + y)])

    #The following net of loops explain that every row should contain all numbers or in another sense, no duplicates, the above loops also play a role in ensuring no duplicates
    for row in range(1,10):
        for x in range(1,10):
            cnf.append([100*row + 10*column + x for column in range(1,10)])

    #The following net of loops explain that every column should contain all numbers or in another sense, no duplicates, the above loops also play a role in ensuring no duplicates
    for column in range(1,10):
        for x in range(1,10):
            cnf.append([100*row + 10*column + x for row in range(1,10)])
    
    #The following code ensures that a 3X3 block satisfies all rules, that is all numbers should be there
    starters=[(1,1),(1,4),(1,7),(4,1),(4,4),(4,7),(7,1),(7,4),(7,7)]
    for (x,y) in starters:
        for d in range(1,10):
            cnf.append([100*row + 10*column + d for row in range(x,x+3) for column in range(y,y+3)])
    
    #The following code ensures already non zero values are taken into consideration
    for row in range(1,10):
        for column in range(1,10):
            if(grid[row-1][column-1]!=0):
                cnf.append([100*row + 10*column + grid[row-1][column-1]])
    
    #The following code gives the cnf to sat solver and gets the solved output if there exist a solution or returns a grid of zeroes if no solution exist.
    with Solver(name='glucose3') as solver:
        solver.append_formula(cnf.clauses)
        if solver.solve():
            model=solver.get_model()
            solution=[[0 for x in range(1,10)] for y in range(1,10)]
            for row in range(1,10):
                for column in range(1,10):
                    for x in range(1,10):
                        if (100*row + 10*column + x) in model:
                            solution[row-1][column-1]=x
            return solution
        else:
            return [[0 for x in range(9)] for y in range(9)]