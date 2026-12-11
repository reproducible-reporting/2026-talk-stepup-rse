#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0
"""Scatter plot of petal length versus petal width, colored by species."""

import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("iris.csv")
fig, ax = plt.subplots(figsize=(4, 2.5), tight_layout=True)
for species, group in df.groupby("species"):
    ax.scatter(
        group["petal_length"],
        group["petal_width"],
        label=species,
        s=10,
    )
ax.set_xlabel("Petal length [cm]")
ax.set_ylabel("Petal width [cm]")
ax.legend()
fig.savefig("petals.pdf")
