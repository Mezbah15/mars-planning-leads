import importlib.util
from pathlib import Path
module_path = Path(__file__).parents[1] / "src" / "lead_generation.py"
spec = importlib.util.spec_from_file_location("lead_generation", module_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

false_positives = [
    "Rajlokkhi kothay pabo?",
    "Uttara te emn premium overcoat kothay pabo?",
    "Uttara te bacchader jonno reasonable price er school bag kothay pabo?",
    "Uttara te affordable price er moddhe valo formal pant kothay pabo?",
    "Arokom hoodie ba same jacket Uttara kothay pabo?",
    "Egulo uttara te kothay pabo?",
]
for text in false_positives:
    score, level, services, intent = mod.score(text, text)
    assert score == 0 and not intent, f"False positive accepted: {text}"

true_positives = [
    "Uttara te bari plan korate chai, bhalo architect keu recommend korben?",
    "ঢাকায় ৫ তলা বাড়ির নকশা করাতে চাই, ভালো আর্কিটেক্ট খুঁজছি",
    "Need a structural engineer for my residential building in Dhaka",
    "রাজউক অনুমোদনের জন্য একজন আর্কিটেক্ট দরকার",
]
for text in true_positives:
    score, level, services, intent = mod.score(text, text)
    assert score >= 65 and intent, f"Buyer request rejected: {text}"

print("PASS: 6 retail false positives rejected.")
print("PASS: 4 genuine building-service buyer examples accepted.")
