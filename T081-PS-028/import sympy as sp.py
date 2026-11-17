import sympy as sp

x, y = sp.symbols('x y')

eq1 = sp.Eq(2*x + 3*y, 4)
eq2 = sp.Eq(5*x + 6*y, 7)

solution = sp.solve((eq1, eq2), (x, y))

print("x =", solution[x])
print("y =", solution[y])