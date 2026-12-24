import pandas as pd
import pickle

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# 1. Load Dataset
print("Loading dataset...")

data = pd.read_csv("dataset/spam.csv", encoding="latin-1")

# Select required columns
data = data.iloc[:, :2]
data.columns = ["label", "message"]

# 2. Data Preprocessing
data.dropna(inplace=True)

data["label"] = data["label"].map({
    "ham": 0,
    "spam": 1
})

print("\nDataset loaded successfully!")
print(data.head())

# 3. Separate Input and Output
X = data["message"]
y = data["label"]

# 4. Convert Text into Numerical Features
vectorizer = TfidfVectorizer(
    stop_words="english",
    max_features=3000
)

X = vectorizer.fit_transform(X)

# 5. Split Dataset
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# 6. Train Machine Learning Model
model = MultinomialNB()

print("\nTraining model...")
model.fit(X_train, y_train)

# 7. Model Prediction
y_pred = model.predict(X_test)

# 8. Model Evaluation
accuracy = accuracy_score(y_test, y_pred)

print("\nModel Training Completed!")
print("Accuracy:", round(accuracy * 100, 2), "%")

print("\nClassification Report:")
print(classification_report(y_test, y_pred))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

# 9. Save Model
with open("spam_model.pkl", "wb") as file:
    pickle.dump(model, file)

with open("vectorizer.pkl", "wb") as file:
    pickle.dump(vectorizer, file)

print("\nModel saved successfully!")