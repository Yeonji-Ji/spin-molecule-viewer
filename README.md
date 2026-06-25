# SAFE-MolGen Molecule Viewer

A simple web app for computing physicochemical properties of extractant molecules from SMILES input.
Built for the NERSC SPIN Hack-a-thon as a learning exercise for container deployment.

## Features

- SMILES input → 2D structure image (RDKit)
- Property calculation: MW, logP, HBD, HBA, SA Score, Tanimoto vs. CyMe₄BTBP
- MySQL-backed analysis history

## Stack

- Flask (Python)
- RDKit (via conda)
- MySQL 8.0
- Docker Compose

## Local Development

```bash
# Build and run
docker compose up --build

# Visit
open http://localhost:5001
```

## SPIN Deployment

1. Build and push the app image to NERSC Harbor:
```bash
docker build -t harbor.nersc.gov/<YOUR_REPO>/molviewer:latest .
docker push harbor.nersc.gov/<YOUR_REPO>/molviewer:latest
```

2. Update `docker-compose.yml` to use the Harbor image instead of `build: .`:
```yaml
app:
  image: harbor.nersc.gov/<YOUR_REPO>/molviewer:latest
```

3. Deploy via SPIN:
```bash
spin deploy --project <YOUR_PROJECT>
```

## Test SMILES

- Aspirin: `CC(=O)Oc1ccccc1C(=O)O`
- CyMe₄BTBP: `CC1(C)CC(=CC1)c1ccnc(-c2cccc(-c3ccnc(-c4cc(C5(C)CC(=CC5)C)ccn4)n3)n2)n1`
- TODGA: `CCCCC(CC)COC(=O)CN(CC(=O)OCC(CC)CCCC)CC(=O)OCC(CC)CCCC`
