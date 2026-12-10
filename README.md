# RouteWise | CVRP Decision Support

RouteWise is a Streamlit application for CVRP planning. It uses only custom group-implemented Clarke-Wright savings, 2-opt, relocate, swap, and iterated perturbation search.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Command-line solver

```powershell
.\.venv\Scripts\python.exe run_solver.py path\to\instance.vrp --time-limit 30 --seed 42
```

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

## Deployment

Push this public repository and select `app.py` in Streamlit Community Cloud. Keep instructor `.vrp` files, `.venv`, credentials and `NOTE.md` out of Git.
