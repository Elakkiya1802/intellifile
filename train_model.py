
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import joblib

documents = [
    # Resumes
    "I am applying for software developer position. My skills are Python Java AWS",
    "Professional experience in software engineering and database management",
    "Education bachelor degree technical skills programming languages projects",
    "Work experience internship skills projects career objective",

    # Invoices
    "Invoice number billing amount total payment due date customer",
    "Purchase order product quantity unit price tax total amount",
    "Payment receipt transaction number invoice date billing details",
    "Company invoice subtotal GST tax amount payable",

    # Certificates
    "This certificate is awarded for successful completion of training",
    "Certificate of achievement issued by institution course completion",
    "This certifies that the student completed the internship program",
    "Awarded certificate for participation and successful completion"
]

labels = [
    "Resume", "Resume", "Resume", "Resume",
    "Invoice", "Invoice", "Invoice", "Invoice",
    "Certificate", "Certificate", "Certificate", "Certificate"
]

model = Pipeline([
    ("tfidf", TfidfVectorizer()),
    ("classifier", LogisticRegression(max_iter=1000))
])

model.fit(documents, labels)

joblib.dump(model, "ml/model.pkl")

print("ML model trained and saved successfully!")
