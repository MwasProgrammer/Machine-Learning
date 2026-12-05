import pandas as pd
import numpy as np
import anthropic
import os
import joblib
from dotenv import load_dotenv
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

load_dotenv()
client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Load data from CSV
df = pd.read_csv("smp_log.csv")
X = df[["sleep_hr", "water_glasses", "bench_kg"]].to_numpy()
y = (df["steps"] >= 10000).astype(int).to_numpy()

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X_train, y_train)

# Save trained model so you do not retrain every time
joblib.dump(clf, "smp_coach_model.pkl")



def get_coaching_message(sleep, water, bench, hit_goal, confidence):

    prompt = (
        f"Athlete logged: sleep {sleep}h, water {water} glasses, "
        f"bench {bench}kg. "
        f"Model predicts: {'HIT GOAL' if hit_goal else 'MISS GOAL'} "
        f"at {confidence:.0%} confidence. "
        "Give a direct 2-sentence coaching response. No filler. No hedging."
    )

    response = client.messages.create(
        model="claude-sonnet-5-5",
         max_tokens=1024,
        output_config={
            "effort": "low"
        },
        system=(
            "You are an SMP performance coach. "
            "Data-driven. Direct. Use two sentences maximum."
        ),
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    # Extract text blocks from Claude's response
    text_blocks = [
        block.text
        for block in response.content
        if block.type == "text"
    ]

    if not text_blocks:
        raise ValueError(
            f"Claude returned no text response. "
            f"Stop reason: {response.stop_reason}",
            f"Output tokens: {response.usage.output_tokens}"
        )

    return "\n".join(text_blocks)



def analyze_day(sleep_hr, water_glasses, bench_kg, day_label=None):
    features = np.array([[sleep_hr, water_glasses, bench_kg]])
    prediction = clf.predict(features)[0]
    confidence = clf.predict_proba(features)[0][prediction]
    coaching = get_coaching_message(sleep_hr, water_glasses, bench_kg, prediction, confidence)
    return {
        "label":      day_label or "Day",
        "hit_goal":  bool(prediction),
        "confidence": confidence,
        "coaching":   coaching,
    }

if __name__ == "__main__":

    print("\n===== SMP COACH PERFORMANCE ANALYSIS =====")

    result = analyze_day(
        sleep_hr=7.5,
        water_glasses=8,
        bench_kg=85,
        day_label="Monday"
    )

    print(f"\nDay: {result['label']}")
    print(f"Goal Prediction: {'HIT GOAL' if result['hit_goal'] else 'MISS GOAL'}")
    print(f"Model Confidence: {result['confidence']:.2%}")

    print("\nAI COACHING FEEDBACK:")
    print(result["coaching"])

    print("\n==========================================")