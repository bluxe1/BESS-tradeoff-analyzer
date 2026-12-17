# BESS-tradeoff-analyzer
Python-based engineering decision support tool for battery energy storage system (BESS) selection. Incorporates generative AI.

## Project Overview
Often times engineers must compare different configurations and solutions, each with their own advantages and disadvantages. One may be over-budget but mechanically advantageous, while another may be less expensive but less effective. Or, multiple options may be feasible but offer nonparallel advantages. This tool is intended to pivot the reliance of decision-making off of intuition or arduous comparison by providing computational evaluation of various engineering configurations against financial, technical, and operational constraints.

Initial development will focus on battery energy storage selection (BESS) to demonstrate functionality. The case study is based on previously developed microgrid design for Kayabwe Ward, Uganda. Please reference my engineering portfolio for further details on my microgrid report!

## Live Demo
https://bess-tradeoff-analyzer.streamlit.app/ 

## Sample Output
### Homepage:
<img width="2854" height="1512" alt="image" src="https://github.com/user-attachments/assets/86734239-0b3c-45af-9a20-439b64feeadf" />

### Figures
<img width="1460" height="904" alt="image" src="https://github.com/user-attachments/assets/f337ec15-3ae5-4da6-bebd-7908f194de3c" />

<img width="87.6" height="108.0" alt="image" src="https://github.com/user-attachments/assets/57b8ad0f-58a2-4a2c-8907-a656a1a7ccb3" />

## Key Features
The model outputs recommended systems based on computational analysis of engineering factors and user-selected ranking criteria weights. It screens for system feasibility (ie. Does it support the required voltage and frequency? Does the number of required units exceed the maximum supported quantity in parallel for off-grid operation?). Systems that require more information to verify feasibility are marked as "conditionally feasible". Weighted ranking is based on minimizing four factors: total estimated cost, excess usable energy capacity, number of units, and cost per usable kWh. Selected weights must sum to 100%. AI generated analysis is incorporated to provide additional decision support, namely by highlighting potential engineering trade-offs and providing recommendations.

## AI Integration
AI generated outputs are informed by the following categories (described briefly): 
1. perspective/role: systems engineer
2. objective: help user choose optimal system
3. context: description of python-based recommendations, scores, ranking, and feasibility categorization. statement and explanation of assumptions and cost estimates.
4. behavioral constraints: provide clear and concise information and strictly base analysis on model output and no outside conclusions or assumptions.
5. output format: shape and conform output format
6. engineering data

AI model used is Gemini 3.1 flash lite

## Validation
Validation was broken down into two phases: model validation and AI validation. 
Model validation assessed the output of the python-based model for different inputs against expected outcomes.
AI validation assessed the AI generated analysis for different inputs against expected outcomes and accurate representation of modelled results. 

Validation test cases and results are accessible within excel file and deployed app. 

## Technology Stack
Python, Pandas, NumPy, Matplotlib, Streamlit, Gemini API, Excel
