---
title: DermaLens API
emoji: 🔬
colorFrom: green
colorTo: blue
sdk: docker
app_port: 8000
pinned: false
---

# DermaLens Backend API

Explainable skin lesion risk analysis API built with FastAPI, PyTorch (ResNet-18 + Grad-CAM), Random Forest, and SHAP.

- Health check: `GET /health`
- Frontend: Vercel static site connected via `frontend/config.js`
