#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0
"""Box plots of sepal length and sepal width, grouped by species."""

import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("iris.csv")
fig, axs = plt.subplots(1, 2, figsize=(5, 2.5), tight_layout=True)
columns = ["sepal_length", "sepal_width"]
for ax, column in zip(axs, columns, strict=True):
    groups = df.groupby("species")[column]
    ax.boxplot(
        [g for _, g in groups],
        tick_labels=list(groups.groups),
        # notch=True,
    )
    ax.set_ylabel(f"{column} [cm]")
fig.savefig("sepals.pdf")
