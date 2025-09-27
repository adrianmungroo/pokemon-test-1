import streamlit as st
import pandas as pd
import numpy as np
import altair as alt

# --------------------------------
# Data Loading & Cleaning
# --------------------------------

@st.cache_data()
def load_pokemon_data(csv_path):

	df = pd.read_csv(csv_path)

	# normalize column names
	df.columns = [c.strip().replace("\n", " ") for c in df.columns]

	column_map = {
		"Type 1": "Type1",
		"Type1": "Type1",
		"Type 2": "Type2",
		"Type2": "Type2",
		"Sp. Atk": "SpAtk",
		"Sp. Def": "SpDef",
		"Special Attack": "SpAtk",
		"Special Defense": "SpDef",
	}
	df = df.rename(columns={k: v for k, v in column_map.items() if k in df.columns})

	# identify numeric stat columns present
	candidate_stats = [
		"HP",
		"Attack",
		"Defense",
		"SpAtk",
		"SpDef",
		"Speed",
		"Total",
	]
	stat_cols = [c for c in candidate_stats if c in df.columns]

	# numeric
	for c in stat_cols:
		df[c] = pd.to_numeric(df[c], errors="coerce")

	# boolean legendary
	df["Legendary"] = df["Legendary"].astype(str).map({
				"True": True,
				"False": False,
			}).fillna(False)

	# fill type2 blanks
	df["Type2"] = df["Type2"].fillna("None").astype(str)

	return df

# -----------------------
# App config
# -----------------------
st.set_page_config(
	page_title="Pokémon Analytics Tutorial",
	page_icon="⚡",
	layout="wide",
)


def main():

	st.title("Streamlit Tutorial")

	# Sidebar controls
	st.sidebar.header("Controls")

	# Load data
	df = load_pokemon_data("./pokemon.csv")

	# Basic dataset summary
	st.write(f"Shape: {df.shape}")
	st.write("Columns:", ", ".join(df.columns.astype(str)))
	
	s = st.slider("Sample size", 1, 10, 5)
	st.dataframe(df.sample(s), width='stretch')
	st.button("Refresh")

	st.markdown("---")






	# Sidebar filters
	filtered = df.copy()

	gens = sorted([g for g in df["Generation"].dropna().unique()])
	
	selected_gens = st.sidebar.multiselect("Generation", gens, default=gens)
	
	filtered = filtered[filtered["Generation"].isin(selected_gens)]


	legendary_filter = st.sidebar.selectbox("Legendary", ["All", "Legendary only", "Non-legendary"])
	
	if legendary_filter == "Legendary only":
		filtered = filtered[filtered["Legendary"] == True]
	elif legendary_filter == "Non-legendary":
		filtered = filtered[filtered["Legendary"] == False]

	types_series = pd.concat([
		filtered["Type1"],
		filtered["Type2"]], ignore_index=True)
	all_types = sorted(types_series.replace("None", np.nan).dropna().unique())
	
	selected_types = st.sidebar.multiselect("Filter by Type (either slot)", all_types)
	
	if selected_types:
		mask = False
		mask = mask | filtered["Type1"].isin(selected_types)
		mask = mask | filtered["Type2"].isin(selected_types)
		filtered = filtered[mask]









	st.header("Type Analytics")

	col1, col2 = st.columns(2)
	
	with col1:
		st.subheader("Primary Type Distribution")
		st.bar_chart(filtered["Type1"].value_counts())

	with col2:
		st.subheader("Top Dual-Type Combinations")
		has_type2 = filtered[filtered['Type2'] != 'None']
		has_type2['Combo'] = has_type2['Type1'] + has_type2['Type2']
		dual = has_type2['Combo'].value_counts().nlargest(10)
		st.bar_chart(dual)

	st.markdown("---")
	st.header("Stat Distributions & Correlations")

	stats_available = ["HP", "Attack", "Defense", "SpAtk", "SpDef", "Speed", "Total"]
	
	colA, colB = st.columns([1,1])		
	with colA:
		st.write("### Box Plots by Primary Type")
		
		x_stat = st.selectbox("Stat to compare", stats_available)
		
		bp = filtered[["Type1", "Name", x_stat]].dropna()

		chart = alt.Chart(bp).mark_boxplot().encode(
			x="Type1",
			y=alt.Y(f"{x_stat}", scale=alt.Scale(zero=False)),
			color="Type1",
			tooltip=["Name", x_stat],
		)
		
		st.altair_chart(chart)

		with colB:
			st.write("### Correlations")
			
			corr = filtered[stats_available + ["Generation"]].corr(numeric_only=True)
			
			st.dataframe(corr.style.background_gradient(cmap="Blues"))

	st.write("### Scatter: Stat vs Stat")
	x_axis = st.selectbox("X", stats_available + ["Generation"], key="xaxis")
	y_axis = st.selectbox("Y", stats_available + ["Generation"], key="yaxis")
	color_by = "Type1"
	scatter = alt.Chart(filtered.dropna(subset=[x_axis, y_axis])).mark_circle(size=60, opacity=0.7).encode(
		x=f"{x_axis}",	
		y=f"{y_axis}",
		color=f"{color_by}",
		tooltip=["Name", "Type1", "Type2", x_axis, y_axis],
	).interactive()
	st.altair_chart(scatter)

	st.markdown("---")

	st.header("Top-N Insights")

	colL, colR = st.columns(2)
	with colL:
		st.write("### Top by Stat")
		chosen = st.selectbox("Stat", stats_available)
		n = st.slider("Show top N", 1, 10, 5)
		cols = ["Name", "Type1", "Type2", chosen]
		st.dataframe(filtered[cols].sort_values(by=chosen, ascending=False).head(n))

	with colR:
		st.write("### Best Average by Primary Type")
		agg = filtered.groupby("Type1")[chosen].mean().sort_values(ascending=False)
		st.bar_chart(agg)

main()