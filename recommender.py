
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Load career dataset
career_data = pd.read_csv("career_data.csv")

# Combine skills and interests
career_data["features"] = (
    career_data["skills"] + " " +
    career_data["interests"]
)

# Create Machine Learning text model
vectorizer = TfidfVectorizer()

career_vectors = vectorizer.fit_transform(
    career_data["features"]
)


# Career Recommendation Function
def recommend_career(skills, interests):

    student_profile = skills + " " + interests

    student_vector = vectorizer.transform(
        [student_profile]
    )

    similarity = cosine_similarity(
        student_vector,
        career_vectors
    )[0]

    career_data["similarity"] = similarity

    recommendations = career_data.sort_values(
        by="similarity",
        ascending=False
    ).head(3)

    return recommendations[
        ["career", "similarity"]
    ].to_dict(orient="records")

# Skill Gap Analysis Function
def analyze_skill_gap(student_skills, career_name):

    # Find selected career
    career = career_data[
        career_data["career"] == career_name
    ]

    if career.empty:
        return None

    # Get required skills
    required_skills = career.iloc[0]["skills"].split(",")

    # Convert skills into lowercase sets
    student_skill_set = {
        skill.strip().lower()
        for skill in student_skills.split(",")
    }

    required_skill_set = {
        skill.strip().lower()
        for skill in required_skills
    }

    # Find matching and missing skills
    matched_skills = sorted(
        student_skill_set & required_skill_set
    )

    missing_skills = sorted(
        required_skill_set - student_skill_set
    )

    return {
        "required_skills": sorted(required_skill_set),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills
    }