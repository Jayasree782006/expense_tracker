from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

# Training data
texts = [
    "pizza burger food",
    "uber ola travel",
    "amazon shopping clothes",
    "electricity bill recharge",
    "movie netflix entertainment",
    "hospital medicine health",
    "course book education"
]

labels = [
    "Food",
    "Travel",
    "Shopping",
    "Bills",
    "Entertainment",
    "Health",
    "Education"
]

# Vectorize
vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(texts)

# Train model
model = MultinomialNB()
model.fit(X, labels)


# Prediction function
def predict_category_ml(text):
    X_test = vectorizer.transform([text])
    return model.predict(X_test)[0]