#   

Goal of this project is to assign labels to CIDOC-CRM graph nodes that lack descriptive labels.  
New labels are generated using LLM

## How to use:
Prerequisite:
- python 3.12.10 (It should work on other versions, but was tested only on 3.12.10)
- CIDOC-CRM graph in rdf format 
- groq.com free account and api key  

Steps:
1. Fill .env file with:
    - API_KEY = groq.com api key
    - GRAPH_FILENAME = file name of graph to load
2. Create venv `python -m venv .venv`
3. Activate venv
    - windows `.venv/Scripts/activate`
    - linux `.venv/bin/activate`
4. Install required packages `python install -r requirements.txt`
5. Adjust config.yml
6. Run label generation `python generateLabels.py` 