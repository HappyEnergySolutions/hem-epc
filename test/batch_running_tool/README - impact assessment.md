# Impact assessment

## Required folder structure for input files

Required folder structure for input files:
```
- test/
    - impact_assessment_results/
        - {commit_id_1}/
            {archetype_1.json}
            {archetype_2.json}
```

## Combine results files from multiple commits and archetypes into one

`collect_impact_assessment_results.py` combines all the result files into a single results file with additional columns for archetype and commit ID, and outputs it as a CSV called "all_results.csv" saved in the results folder.

It also combines all the heat balance results files into a single results file called [???] with the same format.

Example of how to run:
```
python test/batch_running_tool/post_processing/collect_impact_assessment_results.py "test/impact_testing/previous_input_jsons" "test/impact_testing/previous_input_jsons/commit_id_descriptions.csv" DE DA VF DA_HP DE_HP VF_HP
```