# We are going to see how to split text using re library

import re

text = "Hello my guy, today you are going to learn how to use re. Let's try it out"
result = re.split(r'\s', text)

# Now let's say you want to commas and the fullstops
result = re.split(r'([,.]|\s)', text)

"""
Now, our list still includes whitespaces characters,
Optionally we can remove this redundant safely
"""

result = [item for item in result if item.strip()]
# If item.strip() is false, it means we have a white space, then will skip that


"""
Break your strategy into little segments and see which 
Machine Learning/Deep learning techniques work best for
those segments, then find one technique that generalizes
all the techniques outputs
"""