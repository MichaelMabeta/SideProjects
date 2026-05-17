"""This is a simple python code (Used as a prompt) for my strategy"""
import pandas as pd
 
# The first thing we can do is iterate through all the rows using a for loop

number_of_rows = None     # For now, we will declare a variable that represents the number of rows available

for i in range(number_of_rows):   # Iterating through all the rows 1 by 1
    
    """Algorithm starts here"""

    # Step 1: Scan for head and shoulders

    High = None  # Now this is the high of the current candle we are at

    if High[i] < High[i+1] and High[i+2] < High[i+1]:
        pass

