from jobfinder.answers import Field, answer_fields, gpa_option, same_question

F1 = {"firstName": "Alex", "lastName": "Doe", "email": "alex@example.edu", "city": "Chicago", "state": "Illinois", "country": "United States",
      "school": "University of Chicago", "degree": "M.S.", "major": "Applied Data Science", "gpa": "3.43", "schoolStart": "2026-09", "graduation": "2028-05",
      "authorizedToWork": "yes", "needsSponsorshipNow": "no", "needsSponsorshipLater": "yes", "visaStatus": "F-1 student (CPT/OPT)", "usCitizen": "no",
      "permanentResident": "no", "usPerson": "no", "hispanicLatino": "Not", "hearAbout": "LinkedIn", "currentEmployer": "Acme", "currentTitle": "Analyst", "custom": []}
YN = ["Yes", "No"]


def ask(label, type="select", options=None, **kw):
    return answer_fields([Field("k", label, type, options if options is not None else YN, **kw)], F1, kw.pop("ctx", {}) if "ctx" in kw else {})[0]


def test_work_authorization_wordings():
    assert ask("Are you legally authorized to work in the United States?")["value"] == "Yes"
    assert ask("Will you now or in the future require sponsorship for employment visa status (e.g., H-1B)?")["value"] == "Yes"
    assert ask("Do you require sponsorship to start this position?")["value"] == "No"
    assert ask("Are you authorized to work in the US without sponsorship now or in the future?")["value"] == "No"
    a = ask("Are you authorized to work in the U.S. without sponsorship?")
    assert a["value"] == "Yes" and a["confidence"] == "medium"
    assert ask("Are you legally authorized to work in the country where this position is located?")["value"] == "Yes"
    assert ask("Are you a U.S. citizen?")["value"] == "No"
    assert ask("What is your visa status?", options=["US Citizen", "Green Card", "F-1", "H-1B"])["value"] == "F-1"
    opts = ["Yes, without restrictions", "Yes, with restrictions (e.g., visa, work permit)", "No"]
    assert ask("Are you legally authorized to work in the country where this job is located?", options=opts)["value"] == opts[1]
    assert ask("Are you legally authorized to work in the country where this job is located?", options=["Yes, without restrictions", "No"])["value"] == "Yes, without restrictions"
    assert ask("Are you legally authorized to work in the United States?", options=["Yes, I am a U.S. citizen", "No"])["value"] is None
    opts = ["Yes, without restrictions", "Yes, with company sponsorship", "No"]
    assert ask("Are you legally authorized to work in the country where this job is located?", options=opts)["value"] == opts[0]
    assert ask("Are you legally authorized to work in the United States?", options=["Yes, with sponsorship", "Yes, without sponsorship", "No"])["value"] == "Yes, without sponsorship"
    assert ask("Are you legally authorized to work in the United States?", options=["Yes, with sponsorship", "Yes, on a student visa", "No"])["value"] == "Yes, on a student visa"


def test_education_rows_and_gpa():
    fields = [Field("s", "School", "combobox", hint="school--1"), Field("d", "Degree", "combobox", ["Bachelor's Degree", "Master's Degree"], hint="degree--1"),
              Field("m", "Discipline", "combobox", hint="discipline--1"), Field("sm", "Start date month", "combobox", hint="start-month--1")]
    got = {a["key"]: a["value"] for a in answer_fields(fields, F1)}
    assert got == {"s": "University of Chicago", "d": "Master's Degree", "m": "Applied Data Science", "sm": "September"}
    assert gpa_option(["3.5+", "3.0-3.49", "Below 3.0"], "3.43") == "3.0-3.49"


def test_consent_follows_the_setting():
    f = [Field("c", "I certify that the information I have provided is true and accurate", "checkbox")]
    assert answer_fields(f, F1)[0]["value"] is None
    assert answer_fields(f, F1, {"consent": True})[0]["value"] is True


def test_eeo_and_saved_answers():
    assert ask("Are you Hispanic or Latinx?", options=["Yes", "No", "I don't wish to answer"])["value"] == "No"
    assert ask("Gender", options=["Male", "Female", "I don't wish to answer"])["value"] == "I don't wish to answer"
    p = {**F1, "custom": [{"question": "Are you planning on attending NeurIPS in person this year?", "answer": "No"}]}
    assert answer_fields([Field("n", "Will you attend NeurIPS this year in person?", "select", YN)], p)[0]["value"] == "No"
    assert not same_question("Do you have experience with Python?", "Do you have experience with SQL?")


def test_open_questions_need_writing():
    a = answer_fields([Field("w", "Why do you want to work here?", "textarea")], F1)[0]
    assert a["value"] is None and a["needs_writing"]


def test_file_fields_labelled_attach():
    # New Greenhouse forms: the file input's own label is the "Attach" button; the id says which file.
    out = answer_fields([Field("r", "Attach", "file", hint="resume"), Field("c", "Attach", "file", hint="cover_letter"),
                         Field("x", "Resume/CV*", "file", required=True)], {}, {})
    assert [a.get("file") for a in out] == ["resume", "cover_letter", "resume"]
    t = answer_fields([Field("t", "Please provide a copy of your most recent transcript from your highest degree level.*", "file", required=True)], {}, {})
    assert t[0].get("file") == "transcript"


def test_workday_self_identify_page():
    boxes = ["Yes, I have a disability, or have had one in the past", "No, I do not have a disability and have not had one in the past", "I do not want to answer"]
    fields = [Field(str(i), b, "checkbox", []) for i, b in enumerate(boxes)]
    assert [a["value"] for a in answer_fields(fields, {**F1, "disability": "No"})] == [False, True, False]
    assert [a["value"] for a in answer_fields(fields, F1)] == [False, False, True]  # not set: decline
    dates = [Field(x, "Date", "text", [], hint=f"selfIdentifiedDisabilityData--dateSignedOn-dateSection{x}-input") for x in ("Month", "Day", "Year")]
    got = [a["value"] for a in answer_fields(dates, F1)]
    assert len(got[0]) == 2 and len(got[1]) == 2 and len(got[2]) == 4


def test_data_science_major_without_a_data_choice():
    gh = ["Applied Health Services", "Statistics & Decision Theory", "Computer Science", "Economics", "Other"]
    assert ask("Discipline", options=gh)["value"] == "Statistics & Decision Theory"  # Greenhouse has no Data Science
    assert ask("Major", options=["Data Analytics", "Statistics", "Other"])["value"] == "Data Analytics"
    assert ask("Major", options=["Computer Science", "Biology", "Other"])["value"] == "Computer Science"
    assert ask("Field of study", options=["Biology", "History", "Other"])["value"] == "Other"
    assert ask("If other, please specify your major", type="text", options=[])["value"] == "Applied Data Science"
    assert ask("Major / field of study", type="text", options=[])["value"] == "Applied Data Science"


def test_work_authorization_in_the_country_where_based():
    assert ask("Do you currently have legal work authorization in the country where this position is based?")["value"] == "Yes"
    assert ask("What country do you currently reside in?", options=["United States", "Canada"])["value"] == "United States"


def test_legal_name_and_state_region():
    from jobfinder.answers import Field, answer_fields
    prof = {"firstName": "Alex", "middleName": "J", "lastName": "Kim", "state": "Illinois"}
    name, st = answer_fields([
        Field("n", "Please provide your full legal name as it appears on your government ID", "text", [], True),
        Field("s", "Please provide the state/region in which you currently reside.", "combobox", ["New York", "Illinois", "Another State in the US", "APAC"], True),
    ], prof, {})
    assert name["value"] == "Alex J Kim" and st["value"] == "Illinois"


def test_start_date_in_a_date_box():
    from jobfinder.answers import Field, answer_fields
    prof = {"startDate": "2027-06"}
    d, m, t = answer_fields([Field("d", "What is your earliest potential start date?", "date"), Field("m", "Start date", "month"),
                             Field("t", "When can you start?", "text")], prof, {})
    assert d["value"] == "2027-06-01" and m["value"] == "2027-06" and t["value"] == "June 2027"


def test_filler_placeholders_are_ignored():
    from jobfinder.answers import Field, answer_fields
    prof = {"firstName": "Alex", "lastName": "Kim", "startDate": "2027-06"}
    n, d = answer_fields([Field("n", "Name", "text", [], True, "Type here...", "_systemfield_name"),
                          Field("d", "What is your earliest potential start date?", "text", [], True, "Pick date...")], prof, {})
    assert n["value"] == "Alex Kim" and d["value"] == "06/01/2027"  # "Pick date...": a typed date picker


def test_workday_date_parts():
    """A whole-date answer is cut to the one box a Workday date shows ("May 2028" in the month box left "2")."""
    from jobfinder.answers import date_part

    assert [date_part("May 2028", x) for x in ("Month", "Day", "Year")] == ["05", "01", "2028"]
    assert date_part("2027-06-15", "Day") == "15" and date_part("06/2027", "Month") == "06"
    assert date_part("Yes", "Month") == "Yes"


def test_skills_from_profile():
    p = {**F1, "skills": "Python; SQL; R"}
    a = answer_fields([Field("k", "Type to Add Skills", "combobox", [])], p)[0]
    assert a["value"] == ["Python", "SQL", "R"] and a.get("each")
    assert answer_fields([Field("k", "Skills", "text", [])], p)[0]["value"] == "Python, SQL, R"
    assert answer_fields([Field("k", "Type to Add Skills", "combobox", [])], F1)[0]["value"] is None


def test_disability_not_read_as_major():
    opts = ["Yes, I have a disability, or have had one in the past", "No, I do not have a disability and have not had one in the past", "I do not want to answer"]
    q = "How do you know if you have a disability? A disability is a condition that substantially limits one or more of your major life activities."
    assert answer_fields([Field("k", q, "radio", opts)], {**F1, "disability": "No"})[0]["value"] == opts[1]
    assert answer_fields([Field("k", "Major", "combobox", [])], F1)[0]["value"] == "Applied Data Science"


def test_authorization_kind_cpt_for_interns():
    opts = ["CPT", "OPT", "TN (Applicable for citizens of Canada or Mexico)", "J-1", "Other", "I don't know", "Not applicable"]
    q = "If yes, what kind? (If you do not require work authorization sponsorship please select Not Applicable.)"
    assert answer_fields([Field("k", q, "combobox", opts)], F1, {"jobTitle": "2027 Summer Intern, Product Data Science"})[0]["value"] == "CPT"
    assert answer_fields([Field("k", q, "combobox", opts)], F1, {"jobTitle": "Data Scientist"})[0]["value"] == "OPT"


def test_workday_skill_matches():
    from jobfinder.apply.sites import skill_matches

    assert skill_matches("Python", "Python") and skill_matches("Python (Programming Language)", "Python")
    assert skill_matches("Python Numpy", "NumPy") and skill_matches("Pandas Python Library", "Pandas")
    assert not skill_matches("Maya Python", "Python") and not skill_matches("Python Sqlite3", "SQL")
    assert not skill_matches("R Analysis", "R")
