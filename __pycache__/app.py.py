#!/usr/bin/env python
# coding: utf-8

# In[1]:


from flask import Flask, render_template, request
from recommender import get_recommendations

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def index():
    results = []
    query = ""
    if request.method == "POST":
        query = request.form.get("product_name", "")
        results = get_recommendations(query)

    return render_template("index.html", results=results, query=query)

if __name__ == "__main__":
    app.run(debug=True)


# In[ ]:




