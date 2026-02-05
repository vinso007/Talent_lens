# Skill-Based Scoring Mechanism

## Overview
The resume parser now uses a **skill-based scoring system** that allows you to define primary and secondary skills. The system calculates scores based on how many of these skills are found in each resume.

## How It Works

### Scoring Distribution
- **Primary Skills**: 70 points (70% of total score)
- **Secondary Skills**: 30 points (30% of total score)
- **Total Score**: 100 points maximum

### Score Calculation

1. **Primary Skills Scoring (70 points)**
   - Points per skill = 70 ÷ (number of primary skills)
   - Example: If you have 5 primary skills, each skill = 14 points
   - If a skill is found in the resume, the candidate gets those points
   - If not found, they get 0 points for that skill

2. **Secondary Skills Scoring (30 points)**
   - Points per skill = 30 ÷ (number of secondary skills)
   - Example: If you have 3 secondary skills, each skill = 10 points
   - Same matching logic as primary skills

3. **Final Score**
   - Sum of all matched primary skills + sum of all matched secondary skills
   - Maximum score = 100 points
   - Minimum score = 0 points

### Skill Matching

The system uses **case-insensitive text matching** to find skills in resumes:
- Normalizes skill names (removes special characters, converts to lowercase)
- Searches for exact matches or variations
- Example: "React" will match "React.js", "react", "REACT", etc.

## Usage in Dashboard

### Step 1: Enter Primary Skills
In the sidebar, enter your **must-have skills** (comma-separated):
```
Java, Spring Boot, Microservices, SQL
```

### Step 2: Enter Secondary Skills
Enter your **nice-to-have skills** (comma-separated):
```
Docker, Kubernetes, AWS, Git
```

### Step 3: Process Resumes
Click "Process Resumes" and the system will:
1. Extract text from each PDF resume
2. Search for each skill in the resume text
3. Calculate scores based on matches
4. Rank candidates by total score

## Example Scoring

### Scenario:
- **Primary Skills**: Java, Spring Boot, Microservices (3 skills)
- **Secondary Skills**: Docker, AWS (2 skills)

### Points Distribution:
- Each primary skill = 70 ÷ 3 = **23.33 points**
- Each secondary skill = 30 ÷ 2 = **15 points**

### Candidate A (Has all skills):
- Matched: Java ✓, Spring Boot ✓, Microservices ✓, Docker ✓, AWS ✓
- Score: (23.33 × 3) + (15 × 2) = **100 points**

### Candidate B (Missing some):
- Matched: Java ✓, Spring Boot ✓, Docker ✓
- Score: (23.33 × 2) + (15 × 1) = **61.66 points**

### Candidate C (No matches):
- Matched: None
- Score: **0 points**

## Dashboard Features

### Scoring Information Display
- **Overview**: Shows total candidates, average score, recommendations
- **Skill Match Column**: Shows how many primary/secondary skills matched
- **Detailed View**: Breakdown of:
  - Primary skills score (out of 70)
  - Secondary skills score (out of 30)
  - List of matched skills
  - List of missing skills

### Recommendations
The AI still provides recommendations (Interview/Reject) based on:
- Skill-based score
- Overall resume quality
- Experience level
- Project relevance

## Tips for Best Results

1. **Be Specific**: Use exact skill names as they appear in resumes
   - Good: "Spring Boot", "React.js", "Amazon Web Services"
   - Avoid: Generic terms that might match too broadly

2. **Balance Skills**: 
   - Don't have too many primary skills (dilutes points per skill)
   - 3-7 primary skills is optimal
   - 2-5 secondary skills is optimal

3. **Use Variations**: The system handles some variations, but be explicit:
   - "AWS" and "Amazon Web Services" should both be listed if you want to catch both

4. **Review Results**: Check the "Matched Skills" and "Missing Skills" to understand why candidates scored as they did

## Technical Details

### Code Location
- Scoring function: `skill_match_score()` in `demo.py`
- Dashboard integration: `dashboard.py` sidebar and results display

### Matching Algorithm
```python
1. Normalize skill name (lowercase, remove special chars)
2. Normalize resume text
3. Check if normalized skill exists in normalized resume
4. If found, award points; if not, award 0 points
```

### Score Formula
```
Total Score = Σ(Matched Primary Skills × Points Per Primary) 
            + Σ(Matched Secondary Skills × Points Per Secondary)
            
Where:
Points Per Primary = 70 / Number of Primary Skills
Points Per Secondary = 30 / Number of Secondary Skills
```

## Benefits

✅ **Transparent**: You know exactly why each candidate scored as they did  
✅ **Customizable**: Define skills specific to your job requirements  
✅ **Fast**: Skill matching is instant (no AI delay)  
✅ **Objective**: Consistent scoring across all candidates  
✅ **Combined**: Works alongside AI analysis for comprehensive evaluation

