from __future__ import annotations

import pandas as pd
import streamlit as st


def render_table(frame: pd.DataFrame, *, height: int = 340, hide_index: bool = True, key: str | None = None) -> None:
    if frame is None or frame.empty:
        st.info("There are no records to display for this selection.")
        return
    st.dataframe(
        frame,
        width="stretch",
        hide_index=hide_index,
        height=height,
        key=key,
    )
