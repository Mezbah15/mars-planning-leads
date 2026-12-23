import importlib.util
from pathlib import Path
p=Path(__file__).parents[1]/"src"/"lead_generation.py"
s=importlib.util.spec_from_file_location("lead_generation",p)
m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
false=["Rajlokkhi kothay pabo?","Uttara te emn premium overcoat kothay pabo?","Uttara te bacchader jonno reasonable price er school bag kothay pabo?","Uttara te affordable price er moddhe valo formal pant kothay pabo?","Arokom hoodie ba same jacket Uttara kothay pabo??","Egulo uttara te kothay pabo?"]
for x in false:
    assert m.score(x,x)[0] == 0, x
true=["Uttara te bari plan korate chai, bhalo architect keu recommend korben?","ঢাকায় ৫ তলা বাড়ির নকশা করাতে চাই, ভালো আর্কিটেক্ট খুঁজছি","Need a structural engineer for my residential building in Dhaka","রাজউক অনুমোদনের জন্য একজন আর্কিটেক্ট দরকার","জমি আছে, বাড়ি করতে চাই, ভালো ইঞ্জিনিয়ার কেউ জানেন?","Planning to build a house in Bangladesh, can anyone suggest an architect?"]
for x in true:
    assert m.score(x,x)[0] >= 60, x
assert m.is_bangladesh_relevant("Need an architect","looking for house plan","https://facebook.com/post/1")
assert not m.is_bangladesh_relevant("Need an architect in Dubai","house plan","https://facebook.com/post/1")
print("PASS: six shopping examples rejected; six building buyer examples accepted; location test passed")
