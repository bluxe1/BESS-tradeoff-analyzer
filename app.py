import streamlit as st
import engineering_trade_off_analyzer as calc
import pandas as pd
import json
from google import genai
from google.genai import errors
from streamlit.errors import StreamlitSecretNotFoundError
import httpx2
import matplotlib.pyplot as plt
import numpy as np


batteries, user_inputs, assumptions = calc.load_data("Battery_Analyzer.xlsx")

battery_df, battery_data, user_input_dict, assumptions_dict = (
    calc.extract_information(batteries, user_inputs, assumptions)
)

st.set_page_config(
    page_title="Battery Trade-Off Analyzer",
    layout="wide"
)

st.title("Battery Energy Storage Trade-Off Analyzer")

st.write("Evaluate commercial battery storage systems against engineering constraints and economic priorities.")

st.sidebar.header("Engineering Requirements")

critical_daily_energy_demand = st.sidebar.number_input(
    "Critical Daily Energy Demand (kWh/day)",
    value=float(user_input_dict["critical_daily_energy_demand"])
)

required_autonomy = st.sidebar.number_input(
    "Required Autonomy (hours)",
    value=float(user_input_dict["required_autonomy"])
)
peak_critical_load = st.sidebar.number_input(
    "Peak Critical Load (kW)",
    value=float(user_input_dict["peak_critical_load"])
)
required_AC_voltage = st.sidebar.number_input(
    "Required AC Voltage (V)",
    value=float(user_input_dict["required_AC_voltage"])
)
required_AC_frequency = st.sidebar.number_input(
    "Required AC Frequency (Hz)",
    value=float(user_input_dict["required_AC_frequency"])
)
min_ambient_temp = st.sidebar.number_input(
    "Minimum Ambient Temperature (°C)",
    value=float(user_input_dict["min_ambient_temp"])
)
max_ambient_temp = st.sidebar.number_input(
    "Maximum Ambient Temperature (°C)",
    value=float(user_input_dict["max_ambient_temp"])
)
offgrid_required = st.sidebar.toggle(
    "Off-Grid Operation Required",
    value=bool(user_input_dict["offgrid_required"])
)
max_budget = st.sidebar.number_input(
    "Maximum Budget (USD)",
    value=float(user_input_dict["max_budget"])
)

st.sidebar.header("Criteria Weights for Ranking (Total must equal 100%)")

Estimated_total_cost_weight = st.sidebar.number_input(
    "Estimated total cost weight (%)",
    value=float(assumptions_dict["Estimated_total_cost_weight"])
)
Excess_energy_capacity_weight = st.sidebar.number_input(
    "Excess energy capacity weight (%)",
    value=float(assumptions_dict["Excess_energy_capacity_weight"])
)
Number_of_units_weight = st.sidebar.number_input(
    "Number of units weight (%)",
    value=float(assumptions_dict["Number_of_units_weight"])
)
Cost_per_usable_kWh_weight = st.sidebar.number_input(
    "Cost per usable kWh weight (%)",
    value=float(assumptions_dict["Cost_per_usable_kWh_weight"])
)

if Estimated_total_cost_weight + Excess_energy_capacity_weight + Number_of_units_weight + Cost_per_usable_kWh_weight != 100:
    st.sidebar.error("The sum of the weights must equal 100%. Please adjust the values.")
    breakpoint()
else:
    assumptions_dict.update({
        "Estimated_total_cost_weight": Estimated_total_cost_weight,
        "Excess_energy_capacity_weight": Excess_energy_capacity_weight,
        "Number_of_units_weight": Number_of_units_weight,
        "Cost_per_usable_kWh_weight": Cost_per_usable_kWh_weight
    })


user_input_dict.update({
    "critical_daily_energy_demand": critical_daily_energy_demand,
    "required_autonomy": required_autonomy,
    "peak_critical_load": peak_critical_load,
    "required_AC_voltage": required_AC_voltage,
    "required_AC_frequency": required_AC_frequency,
    "min_ambient_temp": min_ambient_temp,
    "max_ambient_temp": max_ambient_temp,
    "offgrid_required": offgrid_required,
    "max_budget": max_budget
})

batteries_unit_energy, batteries_unit_power, batteries_required_unit_quantity, total_nominal_energies, total_usable_energies, total_powers, actual_autonomies, excess_energy_demand_percentages, total_costs, costs_per_usable_kWh = calc.calculate_performance(battery_data, user_input_dict, assumptions_dict)
feasibility, justifications, feasible_models, conditionally_feasible_models, infeasible_models = calc.check_feasibility(battery_data, user_input_dict, batteries_required_unit_quantity, total_costs)
feasible_scores, conditionally_feasible_scores, ranked_feasible_scores, ranked_conditionally_feasible_scores, ranked_cost_scores, ranked_energy_cap_scores, ranked_numb_units_scores, ranked_cost_per_kWh_scores = calc.sort_and_rank_models(battery_data,
    feasibility,
    feasible_models,
    conditionally_feasible_models,
    total_costs,
    excess_energy_demand_percentages,
    batteries_required_unit_quantity,
    costs_per_usable_kWh,
    assumptions_dict)

feasible_models_list = list(ranked_feasible_scores.keys())
cond_feasible_models_list = list(ranked_conditionally_feasible_scores.keys())
pot_feasible_models_list = feasible_models_list + cond_feasible_models_list

ranked_cost_scores_list = [ranked_cost_scores[model] for model in pot_feasible_models_list]
ranked_energy_cap_scores_list = [ranked_energy_cap_scores[model] for model in pot_feasible_models_list]
ranked_numb_units_scores_list = [ranked_numb_units_scores[model] for model in pot_feasible_models_list]
ranked_cost_per_kWh_scores_list = [ranked_cost_per_kWh_scores[model] for model in pot_feasible_models_list]

st.header("Feasibility and Ranking Results")


if len(feasible_models) == 0:
    st.write("No feasible battery models found based on the provided requirements.")
else:
    topmodel = list(ranked_feasible_scores.keys())[0]
    st.success(f'Recommended Configuration: **{topmodel}** with a score of **{ranked_feasible_scores[topmodel]}/100**')
    col2, col3, col4, col5 = st.columns(4)

    col2.metric("Estimated Cost (USD)", f'${total_costs[topmodel]:,.0f}')
    col3.metric("Number of Units", batteries_required_unit_quantity[topmodel])
    col4.metric("Excess Energy Capacity (%)", f'{excess_energy_demand_percentages[topmodel]:.2f}%')
    col5.metric("Cost per Usable kWh (USD/kWh)", f'${costs_per_usable_kWh[topmodel]:.2f}')

    st.divider()
    #make figure displaying ranking weights
    fig_weights, ax = plt.subplots(figsize=(3,3))

    labels = list(assumptions_dict.values())[-4:]
    labels = [str(label) + "%" for label in labels]

    legend_labels = list(assumptions_dict.keys())[-4:]
    colors = ["lightsteelblue", "cornflowerblue", "royalblue", "midnightblue"]

    ax.pie(list(assumptions_dict.values())[-4:], labels=labels, colors = colors, startangle=90)
    ax.set_title("Ranking Criteria Weights")
    ax.legend(legend_labels, loc="upper center", bbox_to_anchor = (0.5, -0.05))


    fig_breakdown, ax = plt.subplots(figsize=(8,5))

    ax.barh(pot_feasible_models_list, ranked_cost_scores_list, label = "Estimated cost", color = colors[0])
    ax.barh(pot_feasible_models_list, ranked_energy_cap_scores_list, left = ranked_cost_scores_list, label = "Excess energy capacity", color = colors[1])
    ax.barh(pot_feasible_models_list, ranked_numb_units_scores_list, left = np.array(ranked_cost_scores_list) + np.array(ranked_energy_cap_scores_list), label = "Number of units", color = colors[2])
    ax.barh(pot_feasible_models_list, ranked_cost_per_kWh_scores_list, left = np.array(ranked_cost_scores_list) + np.array(ranked_numb_units_scores_list) + np.array(ranked_energy_cap_scores_list), label = "Cost per usable kWh", color = colors[3])

    ax.set_xlim(0, 100)
    ax.axhline(y=len(feasible_models_list)-0.5, color="lightgray", linewidth=0.8)
    ax.set_xlabel("Weighted Score (out of 100)")
    ax.set_title("Weighted Score Breakdown")
    ax.invert_yaxis()
    ax.legend()
    fig_breakdown.tight_layout()

    col1, col2 = st.columns([1,2], gap="medium")

    col1.pyplot(fig_weights)
    col2.pyplot(fig_breakdown)
    plt.close(fig_breakdown)
    plt.close(fig_weights)

    st.divider()

if len(feasible_models) == 0:
    st.write("No feasible battery models found based on the provided requirements.")
else:
    st.subheader("Feasible Battery Models")

    rows1 = []
    for i in range(len(ranked_feasible_scores)):
        model = list(ranked_feasible_scores.keys())[i]
        score = ranked_feasible_scores[model]
        cost = total_costs[model]
        num_units = batteries_required_unit_quantity[model]
        excess_energy_capacity = excess_energy_demand_percentages[model]
        cost_per_usable_kWh = costs_per_usable_kWh[model]

        rows1.append({
            "Rank": i + 1,
            "Model": model,
            "Score": score,
            "Cost (USD)": cost,
            "Number of Units": num_units,
            "Excess Energy Capacity (%)": excess_energy_capacity,
            "Cost per Usable kWh (USD/kWh)": cost_per_usable_kWh
            })
    df = pd.DataFrame(rows1)

    st.dataframe(df, hide_index=True)



if len(ranked_conditionally_feasible_scores) == 0:
    st.write("No conditionally feasible battery models found based on the provided requirements.")
else:
    st.subheader("Conditionally Feasible Battery Models")
    rows2 = []
    for i in range(len(ranked_conditionally_feasible_scores)):
        model = list(ranked_conditionally_feasible_scores.keys())[i]
        score = ranked_conditionally_feasible_scores[model]
        cost = total_costs[model]            
        num_units = batteries_required_unit_quantity[model]
        excess_energy_capacity = excess_energy_demand_percentages[model]
        cost_per_usable_kWh = costs_per_usable_kWh[model]
        verification_needed = justifications[model]

        rows2.append({
            "Rank": i + 1,
            "Model": model,
            "Score": score,
            "Cost (USD)": cost,
            "Number of Units": num_units,
            "Excess Energy Capacity (%)": excess_energy_capacity,
            "Cost per Usable kWh (USD/kWh)": cost_per_usable_kWh,
            "Verification Needed": verification_needed
            })
    df = pd.DataFrame(rows2)

    st.dataframe(df, hide_index=True)



if len(infeasible_models) == 0:
    st.write("No infeasible battery models found based on the provided requirements.")
else:
    st.subheader("Infeasible Battery Models")
    rows3 = []
    for i in range(len(infeasible_models)):
        model = infeasible_models[i]
        justification = justifications[model]

        rows3.append({
            "Model": model,
            "Justification": justification
        })
    df = pd.DataFrame(rows3)
    st.dataframe(df, hide_index=True)

## AI Assistent

if len(ranked_feasible_scores) == 0:
    recommended_configuration = None
else:
    recommended_configuration = {
        "model": topmodel,
        "score": ranked_feasible_scores[topmodel],
        "cost": total_costs[topmodel],
        "number_of_units": batteries_required_unit_quantity[topmodel],
        "excess_energy_capacity": excess_energy_demand_percentages[topmodel],
        "cost_per_usable_kWh": costs_per_usable_kWh[topmodel],
        'usable_energy_kWh': total_usable_energies[topmodel],
        'actual_autonomy_hours': actual_autonomies[topmodel]
    }
if len(ranked_feasible_scores) == 0:
    feasible_configurations = None
else:
    feasible_configurations = {
        "models": feasible_models,
        "scores": ranked_feasible_scores,
        "costs": {model: total_costs[model] for model in feasible_models},
        "number_of_units": {model: batteries_required_unit_quantity[model] for model in feasible_models},
        "excess_energy_capacity": {model: excess_energy_demand_percentages[model] for model in feasible_models},
        "cost_per_usable_kWh": {model: costs_per_usable_kWh[model] for model in feasible_models},
        "usable_energy_kWh": {model: total_usable_energies[model] for model in feasible_models},
        "actual_autonomy_hours": {model: actual_autonomies[model] for model in feasible_models}
    }

if len(ranked_conditionally_feasible_scores) == 0:
    conditionally_feasible_configurations = None
else:
    conditionally_feasible_configurations = {
        "models": conditionally_feasible_models,
        "scores": ranked_conditionally_feasible_scores,
        "costs": {model: total_costs[model] for model in conditionally_feasible_models},
        "number_of_units": {model: batteries_required_unit_quantity[model] for model in conditionally_feasible_models},
        "excess_energy_capacity": {model: excess_energy_demand_percentages[model] for model in conditionally_feasible_models},
        "cost_per_usable_kWh": {model: costs_per_usable_kWh[model] for model in conditionally_feasible_models},
        "usable_energy_kWh": {model: total_usable_energies[model] for model in conditionally_feasible_models},
        "actual_autonomy_hours": {model: actual_autonomies[model] for model in conditionally_feasible_models},
        "justifications": {model: justifications[model] for model in conditionally_feasible_models}
    }
if len(infeasible_models) == 0:
    infeasible_configurations = None
else:
    infeasible_configurations = {
        "models": infeasible_models,
        "justifications": {model: justifications[model] for model in infeasible_models}
    }

assumptions_dict["Cost_derivation"] = "IRENA pricing estimates per battery unit and power capacity, not actual manufacturer quotes. Installation costs not included."


analysis_data = {
    "engineering_requirements": user_input_dict,
    "modelling_assumptions_and_ranking_weights": assumptions_dict,
    "recommended_configuration": recommended_configuration,
    "feasible_configurations": feasible_configurations,
    "conditionally_feasible_configurations": conditionally_feasible_configurations,
    "infeasible_configurations": infeasible_configurations
}

analysis_json = json.dumps(analysis_data, indent=2)

prompt = f"""

ROLE: Analyze and present the results of a battery energy storage 
systems (BESS) trade-off analysis based on engineering requirements
from the perspective of a systems engineer specializing in BESS, 
microgrid design, and economic analysis. 

OBJECTIVE: Given different BESS configurations,  
help the user to choose the optimal configuration for their design 
based on engineering requirements and desired criterion weighting. 

CONTEXT: Feasibility was determined based on whether each BESS met 
the given engineering requirements. Conditional feasibility represents
cases where the BESS may meet the requirements but requires further 
manufacturer verification. Costs were determined using IRENA pricing 
estimates based on USD/kWh and USD/kW combined. Notably, cost estimates 
do not include installation costs 
and are not directly from the manufacturer. Thus, costs represent 
educated estimates rather than exact product pricing. Acknowledge the
priving methodology as a limitation and strictly as estimates. All financial
comparisons and statements should be clearly marked as modeled costs.
Reliability of configurations has not been assessed. Performance nor performance
robustness have not been assessed. The number of units has not been 
quantified into an impact on installation or configuration complexity.
Oversizing does not necessarily imply inefficiency. Rankings were determined based on user determined weights for the ranking criteria: 
estimated total cost, excess energy capacity, number of units, 
and cost per usable kWh. Ranking is not indicative of efficiency.
Therefore, the score represents four weighted criteria. 
Minimization objectives are as follows:
1. Minimize excess energy capacity
2. Minimize cost per usable kWh
3. Minimize total cost
4. Minimize number of units 
All configurations are modeled and should not be claimed to be verified. 
High costs and excess capacity may reduce weighted scores but
do not independently establish infeasibility unless an explicit
engineering or budget constraint is violated. Use only the
provided justifications to explain feasibility classifications.

BEHAVIORAL CONSTRAINTS: Provide clear, succinct explanations and 
recommendations. Avoid provided redundant information. Avoid providing
highly technical explanations that may be difficult for users without
technical engineering backgrounds to understand. Avoid providing 
recommendations that are not supported by the analysis results. Only 
provide recommendations that are supported by the analysis results. 
Do not provide recommendations that are only supported by assumptions
or information that is not verified by the analysis results. Replace 
repetitive statements with explicit rules. Do not overstate or misrepresent
calculated results. Acknowledge the limitations of the analysis and
pricing methodology. Strictly use the appropriate units and terminology
for all values. Do not overstate verification. Do not confuse cost
per usable kWh with electrical efficiency. Do not confuse autonomy with
capacity. Do not confuse excess energy capacity with autonomy. 
- Preserve all numerical units exactly as defined in the engineering data.
- Distinguish energy capacity (kWh), power (kW), autonomy (hours),
  and excess energy capacity (%).
- Overall weighted scores do not represent electrical efficiency,
  cost efficiency, or reliability.
- Do not characterize excess capacity as wasted energy.
- Do not make claims regarding reliability, safety, or performance
  beyond the supplied calculations.
- Describe all financial savings as estimates.
- Explicitly state that pricing excludes installation costs and
  is based on benchmark estimates.
- Quantify potential cost savings when comparing the recommended
  configuration with lower-cost conditional alternatives.
- Distinguish quantitative findings from qualitative inferences.
  Describe potential engineering implications using conditional
  language and avoid definitive claims about unmeasured performance.
- strictly avoid making unsupport claims or conclusions
- distinguish weighted scores from rankings. rankings are the order of the score within
its category. weighted scores are the weighted score out of 100 based on user-defined
criteria weights.
- - Distinguish weighted scores from ordinal rankings.
- Distinguish reasons for feasibility classification from
  reasons for lower optimization scores.



OUTPUT FORMAT: Provide a clear, concise summary of the analysis results.
Then, describe the recommended configuration and why it is recommended.
Next, briefly describe the trade-offs for all feasible configurations and 
why the recommended configuration is preferred. Then, describe the 
trade-offs between the conditionally feasible configurations and why, 
if verified, they would or would not be recommended over the recommended 
configuration. Finally, describe the infeasible configurations 
and why they are infeasible. Ensure the output is clear, understandable,
and visually easy to read. Limit discussion to meaningful alternatives and 200 words. 
Conform to the following output format:
1. Recommended Configuration Summary
2. Key Trade-Offs for Feasible Configurations
3. Key Trade-Offs for Conditionally Feasible Configurations
4. Cost-saving Opportunities and Verification Needs

ENGINEERING DATA: {analysis_json}
"""

st.subheader("AI Assistant: Analysis of Trade-Off Results")

if st.button("**Generate Engineering Analysis**"):

    try:

        with st.spinner("Analyzing BESS configurations..."):

            client = genai.Client(
                api_key=st.secrets["GEMINI_API_KEY"]
            )

            response = client.models.generate_content(
                model = "gemini-3.1-flash-lite",
                contents = prompt
            )

            st.markdown(response.text)
    except Exception:
        st.warning("AI Analysis is currently unavailable. Please try again later.")



st.expander("Project Overview").markdown("""

# Project Overview

## 1. Problem Definition and Scope
### 1.1 Problem Statement
Often times engineers must compare different configurations and solutions, each with their own advantages and disadvantages. One may be over-budget but mechanically advantageous, while another may be less expensive but less effective. Or, multiple options may be feasible but offer nonparallel advantages. This tool is intended to pivot the reliance of decision-making off of intuition or arduous comparison by providing computationalevaluation of various engineering configurations against financial, technical, and opertational constraints.

Initial development will focus on battery energy storage selection (BESS) to demonstrate functionality. The case study is based on previously developed microgrid design for Kayabwe Ward, Uganda. Please reference my engineering portfolio for further details on my microgrid report!

### 1.2 Intended Users
This tool is suited for engineers wanting to make quick, informed configuration selection decisions and non-engineers who may need to compare options without the technical background to effectively analyze them.

### 1.3 Engineering Constraints
With respect to BESS selection, constraints are as follows:
1. Minimum useable energy capacity
2. Minimim continuous discharge power (ie. peak critical load)
3. Maximum cost
4. Maximum allowable number of units
5. Required AC voltage and frequency
6. Operating temperature range
7. Off-grid compatibility (if required)

### 1.4 Optimization Objectives
1. Minimize excess energy capacity
2. Minimize cost per usable kWh
3. Minimize total cost
4. Minimize number of units --> minimize installation complexity

### 1.5 Inputs & Outputs
User Inputs:
- required autonomy
- daily critical load demand
- peak critical load
- required AC voltage
- required AC frequency
- minimum ambient temperature
- maximum ambient temperature
- off-grid operation requirement
- budget

Manufacturer Specification Inputs:
- maximum number of allowable units (from manufacturer specifications)

Weights for optimization objectives:
- estimated total cost weight
- excess energy capacity weight
- number of units weight
- cost per usable kWh weight

Outputs:
- ranking of feasible and conditionally feasible models
- computational score
- total cost
- cost per usable kWh
- number of units needed 
- excess energy capacity percentage
- list of infeasible models

### 1.6 Assumptions & Limitations
One limitation of this case study is that its cost analysis is based on IRENA pricing estimates and not actual manufacturer quotes. This is due to the lack of publicly available manufacturer pricing data. Additionally, the tool does not account for installation costs, which can vary significantly. Additionally, when manufacturer specifications such as DoD and discharge efficiency are not provided, default values are assumed. 

""")

model_validation_df = pd.read_excel(
    "Battery_Analyzer.xlsx",
    sheet_name="Model_Validation"
)

AI_validation_df = pd.read_excel(
    "Battery_Analyzer.xlsx",
    sheet_name="AI_Validation"
)

with st.expander("Model Validation & Testing"):
    st.write("""
    The tool was tested across a range of engineering
    requirements, financial constraints, and user-input ranking
    weights to verify calculation accuracy and decision logic.
    """)

    st.dataframe(model_validation_df, hide_index=True)

with st.expander("AI Validation & Testing"):
    st.write("""
    The AI assistant was tested across several engineering requirements,
    financial constraints, and user-input ranking weights to
    verify decision logic and correct representation of results. 
    """)

    st.dataframe(AI_validation_df, hide_index=True)