import fitz
from ollama import Client
import json
import os
import re
from pathlib import Path

def extract_text_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    return text


def normalize_skill(skill):
    """Normalize skill name for matching (lowercase, remove special chars)"""
    return re.sub(r'[^\w\s]', '', skill.lower().strip())


def skill_match_score(resume_text, primary_skills, secondary_skills):
    """
    Calculate skill-based match scores (normalized to 0-100).
    
    Args:
        resume_text: Text content of the resume
        primary_skills: List of primary skills
        secondary_skills: List of secondary skills
    
    Returns:
        dict with normalized scores (0-100) and matched skills
    """
    resume_lower = resume_text.lower()
    normalized_resume = normalize_skill(resume_text)
    
    # Primary skills scoring (normalized to 0-100)
    primary_matched = []
    primary_match_count = 0
    
    for skill in primary_skills:
        skill_normalized = normalize_skill(skill)
        # Check for exact match or variations
        if skill_normalized in normalized_resume or skill.lower() in resume_lower:
            primary_matched.append(skill)
            primary_match_count += 1
    
    # Calculate primary score as percentage (0-100)
    primary_score = (primary_match_count / len(primary_skills) * 100) if primary_skills else 0
    
    # Secondary skills scoring (normalized to 0-100)
    secondary_matched = []
    secondary_match_count = 0
    
    for skill in secondary_skills:
        skill_normalized = normalize_skill(skill)
        # Check for exact match or variations
        if skill_normalized in normalized_resume or skill.lower() in resume_lower:
            secondary_matched.append(skill)
            secondary_match_count += 1
    
    # Calculate secondary score as percentage (0-100)
    secondary_score = (secondary_match_count / len(secondary_skills) * 100) if secondary_skills else 0
    
    # Find missing skills
    missing_primary = [s for s in primary_skills if s not in primary_matched]
    missing_secondary = [s for s in secondary_skills if s not in secondary_matched]
    
    return {
        'primary_score': round(primary_score, 2),  # 0-100
        'secondary_score': round(secondary_score, 2),  # 0-100
        'primary_matched': primary_matched,
        'secondary_matched': secondary_matched,
        'missing_primary': missing_primary,
        'missing_secondary': missing_secondary,
        'primary_match_count': primary_match_count,
        'secondary_match_count': secondary_match_count,
        'total_primary_skills': len(primary_skills),
        'total_secondary_skills': len(secondary_skills)
    }


def calculate_weighted_score(primary_score, secondary_score, llm_score, 
                            primary_weight, secondary_weight, llm_weight):
    """
    Calculate weighted final score from three components.
    
    Args:
        primary_score: Primary skills score (0-100)
        secondary_score: Secondary skills score (0-100)
        llm_score: LLM/AI generated score (0-100)
        primary_weight: Weight for primary skills (0-100)
        secondary_weight: Weight for secondary skills (0-100)
        llm_weight: Weight for LLM score (0-100)
    
    Returns:
        Final weighted score (0-100)
    """
    # Normalize weights to sum to 100
    total_weight = primary_weight + secondary_weight + llm_weight
    if total_weight == 0:
        return 0
    
    # Calculate weighted average
    weighted_score = (
        (primary_score * primary_weight) +
        (secondary_score * secondary_weight) +
        (llm_score * llm_weight)
    ) / total_weight
    
    return round(min(100, max(0, weighted_score)), 2)


def screen_resume(resume_text, job_description, primary_skills=None, secondary_skills=None, verbose=False):
    """
    Screen resume using AI analysis and return LLM score.
    
    Args:
        resume_text: Text content of the resume
        job_description: Job description text
        primary_skills: List of primary skills (for context in prompt)
        secondary_skills: List of secondary skills (for context in prompt)
        verbose: If True, print warnings for parsing errors
    
    Returns:
        tuple: (ai_result_json_string, llm_score)
    """
    # Calculate skill-based scores if skills are provided (for prompt context)
    skill_score_data = None
    if primary_skills or secondary_skills:
        skill_score_data = skill_match_score(
            resume_text, 
            primary_skills or [], 
            secondary_skills or []
        )
    
    prompt = f"""
    You are a Senior Technical Recruiter with 20 years of experience. 
    Your goal is to objectively evaluate a candidate based on a Job Description (JD).

    JOB DESCRIPTION:
    {job_description}

    CANDIDATE RESUME:
    {resume_text}
    
    ROLE CLASSIFICATION AND MATCHING:
    Step 1: Identify the REQUIRED role from the JD (e.g., "Java Developer" = Developer, "QA Engineer" = Tester, etc.)
    Step 2: Classify the candidate's PRIMARY role based on their resume. Analyze their job titles, responsibilities, and experience.
    
    Common role categories:
    - Developer/Software Engineer: Writes code, develops applications, builds features, implements solutions
    - Tester/QA Engineer: Tests applications, writes test cases, performs manual/automated testing, quality assurance
    - Business Analyst (BA): Analyzes business requirements, creates documentation, bridges business and technical teams
    - Project Manager (PM): Manages projects, coordinates teams, handles timelines and resources
    - DevOps Engineer: Infrastructure, CI/CD, deployment, cloud management
    - Data Engineer/Data Scientist: Works with data pipelines, analytics, machine learning
    - UI/UX Designer: Designs user interfaces and experiences
    - Other: Specify if the role doesn't fit above categories
    
    CRITICAL ROLE MATCHING RULE:
    - If the JD requires a DEVELOPER role but the candidate's PRIMARY role is TESTER/QA: This is a MAJOR MISMATCH. 
      The candidate should be REJECTED or scored VERY LOW (0-30) regardless of skill matches.
    - If the JD requires a TESTER/QA role but the candidate's PRIMARY role is DEVELOPER: This is a MAJOR MISMATCH.
      The candidate should be REJECTED or scored VERY LOW (0-30) unless they have significant testing experience.
    - If the JD requires a DEVELOPER role but the candidate is BA, PM, or other non-technical role: This is a MISMATCH.
      Score should be LOW (0-40) unless they have strong development experience.
    - Role alignment is CRITICAL. A candidate with perfect skill matches but wrong role type should NOT be recommended.
    
    Identify the candidate's PRIMARY role (the role they have spent most of their career in or are currently in).
    """
    
    if skill_score_data:
        primary_match_pct = skill_score_data['primary_score']
        secondary_match_pct = skill_score_data['secondary_score']
        total_skills_matched = skill_score_data['primary_match_count'] + skill_score_data['secondary_match_count']
        total_skills = skill_score_data['total_primary_skills'] + skill_score_data['total_secondary_skills']
        
        prompt += f"""
    
    SKILL MATCHING RESULTS (ALREADY CALCULATED):
    - Primary Skills Matched: {skill_score_data['primary_match_count']}/{skill_score_data['total_primary_skills']} = {primary_match_pct:.1f}% match
      Matched Skills: {', '.join(skill_score_data['primary_matched']) if skill_score_data['primary_matched'] else 'None'}
      Missing Skills: {', '.join(skill_score_data['missing_primary']) if skill_score_data['missing_primary'] else 'None'}
    
    - Secondary Skills Matched: {skill_score_data['secondary_match_count']}/{skill_score_data['total_secondary_skills']} = {secondary_match_pct:.1f}% match
      Matched Skills: {', '.join(skill_score_data['secondary_matched']) if skill_score_data['secondary_matched'] else 'None'}
      Missing Skills: {', '.join(skill_score_data['missing_secondary']) if skill_score_data['missing_secondary'] else 'None'}
    
    - Overall Skill Match: {total_skills_matched}/{total_skills} skills matched ({((total_skills_matched/total_skills)*100) if total_skills > 0 else 0:.1f}%)
    """
        
        # Adjust prompt based on skill match percentage
        if primary_match_pct >= 80:
            skill_guidance = "CRITICAL: The candidate has matched 80%+ of PRIMARY skills. This is excellent. Your match_score should be HIGH (70-100) unless there are major red flags in experience or other critical factors."
        elif primary_match_pct >= 60:
            skill_guidance = "IMPORTANT: The candidate has matched 60-79% of PRIMARY skills. This is good. Your match_score should be MODERATE-HIGH (60-85) considering both skill match and overall fit."
        elif primary_match_pct >= 40:
            skill_guidance = "NOTE: The candidate has matched 40-59% of PRIMARY skills. This is moderate. Your match_score should be MODERATE (40-70) based on skill match and other factors."
        else:
            skill_guidance = "WARNING: The candidate has matched less than 40% of PRIMARY skills. This is low. Your match_score should be LOW-MODERATE (20-50) unless there are exceptional other qualifications."
        
        prompt += f"""
    
    TASK:
    Analyze the resume against the JD. Look for key skills, experience levels, and project relevance.
    Be strict but fair. "React" matches "React.js". "AWS" matches "Amazon Web Services".
    
    {skill_guidance}
    
    SCORING GUIDELINES (APPLY IN THIS ORDER):
    
    PRIORITY 1 - ROLE MATCHING (MOST CRITICAL):
    - If JD requires DEVELOPER but candidate is TESTER/QA: match_score = 0-30, recommendation = "Reject"
    - If JD requires DEVELOPER but candidate is BA/PM/Other non-developer: match_score = 0-40, recommendation = "Reject"
    - If JD requires TESTER/QA but candidate is DEVELOPER: match_score = 0-30, recommendation = "Reject"
    - Role mismatch is a DISQUALIFIER. Do NOT give high scores (above 40) to candidates with role mismatches, regardless of skill matches.
    
    PRIORITY 2 - SKILL AND EXPERIENCE MATCHING (only if role matches):
    - If PRIMARY skills match is 80%+ AND experience/projects align AND role matches: match_score should be 75-100
    - If PRIMARY skills match is 60-79% AND experience/projects align AND role matches: match_score should be 60-85
    - If PRIMARY skills match is 40-59% AND role matches: match_score should be 40-70 (depending on other factors)
    - If PRIMARY skills match is <40% AND role matches: match_score should be 20-50 (unless exceptional circumstances)
    
    CRITICAL: A candidate with 100% primary skill match but WRONG ROLE TYPE (e.g., Tester for Developer role) should score 0-30, NOT 70+.
    The match_score MUST reflect role alignment FIRST, then skill matching.
    """
    else:
        prompt += """
    TASK:
    Analyze the resume against the JD. Look for key skills, experience levels, and project relevance.
    Be strict but fair. "React" matches "React.js". "AWS" matches "Amazon Web Services".
    
    SCORING GUIDELINES (APPLY IN THIS ORDER):
    
    PRIORITY 1 - ROLE MATCHING (MOST CRITICAL):
    - If JD requires DEVELOPER but candidate is TESTER/QA: match_score = 0-30, recommendation = "Reject"
    - If JD requires DEVELOPER but candidate is BA/PM/Other non-developer: match_score = 0-40, recommendation = "Reject"
    - If JD requires TESTER/QA but candidate is DEVELOPER: match_score = 0-30, recommendation = "Reject"
    - Role mismatch is a DISQUALIFIER. Do NOT give high scores (above 40) to candidates with role mismatches.
    
    PRIORITY 2 - SKILL AND EXPERIENCE MATCHING (only if role matches):
    - If role matches AND skills/experience align well: match_score should be 60-100
    - If role matches AND skills/experience are moderate: match_score should be 40-70
    - If role matches BUT skills/experience are weak: match_score should be 20-50
    
    CRITICAL: The final match_score MUST reflect role alignment FIRST, then skill matching. 
    A candidate with wrong role type should NEVER score above 40, regardless of other qualifications.
    """
    
    prompt += """
    OUTPUT FORMAT:
    Provide the response in valid JSON format only. Do not add any conversational text.
    structure:
    {{
        "candidate_name": "extracted name",
        "candidate_role": "Developer" or "Tester" or "Business Analyst" or "Project Manager" or "DevOps Engineer" or "Data Engineer" or "UI/UX Designer" or "Other",
        "match_score": "0-100",
        "key_strengths": ["list of 3 key strengths"],
        "missing_critical_skills": ["list of missing skills"],
        "recommendation": "Interview" or "Reject",
        "reasoning": "A 2-sentence summary of why."
    }}
    
    IMPORTANT: The "candidate_role" field must be one of the standard role categories listed above. 
    Choose the role that best represents the candidate's PRIMARY experience and current position.
    """

    # Get Ollama host from environment variable or use default
    ollama_host = os.getenv('OLLAMA_HOST', 'http://192.168.2.36:2255')
    client = Client(host=ollama_host)
    
    response = client.chat(
        model="deepseek-coder-v2:latest",
        messages=[
            {'role': 'user', 'content': prompt},
        ]
    )

    ai_result = response['message']['content']
    
    # Extract LLM score from the response
    llm_score = 0
    try:
        clean_json = ai_result.replace("```json", "").replace("```", "").strip()
        ai_data = json.loads(clean_json)
        
        # Get match_score - handle both string and numeric values
        match_score_value = ai_data.get('match_score', 0)
        
        # Convert to int, handling string values
        if isinstance(match_score_value, str):
            # Remove any non-numeric characters and convert
            match_score_value = ''.join(filter(str.isdigit, match_score_value))
            if match_score_value:
                llm_score = int(match_score_value)
            else:
                llm_score = 0
        elif isinstance(match_score_value, (int, float)):
            llm_score = int(match_score_value)
        else:
            llm_score = 0
            
        # Ensure score is within valid range
        llm_score = max(0, min(100, llm_score))
        
    except json.JSONDecodeError as e:
        # JSON parsing failed - log the error if verbose
        if verbose:
            print(f"  ⚠️ Warning: Failed to parse LLM JSON response: {e}")
            print(f"  Raw response: {ai_result[:200]}...")
        llm_score = 0
    except Exception as e:
        # Other errors - log if verbose
        if verbose:
            print(f"  ⚠️ Warning: Error extracting LLM score: {e}")
        llm_score = 0
    
    return ai_result, llm_score

# 1. Define the Job Description (The Standard)
job_description = """
A 4+ years experienced Java Developer (Mid-Senior level)
designs, develops, and maintains high-performance, scalable backend applications using Core Java, Spring Boot, and Microservices. Responsibilities include API development, database management (SQL/NoSQL), cloud integration (AWS), and mentoring junior team members. 
Key Requirements & Skills (4+ Years Experience)

    Core Technical Skills: Strong Proficiency in Java, Spring Boot, Spring MVC, Hibernate/JPA, and Microservices architecture.
    Database & API: Extensive experience with SQL (Oracle, MySQL, PostgreSQL) and designing RESTful APIs.
    Tools & Methodologies: Experience with Maven/Gradle, JUnit/Mockito, Docker/Kubernetes, and Git.
    Soft Skills: Proven ability to work in Agile/Scrum teams, strong problem-solving skills, and experience with code reviews.
    Education: Bachelor's degree in Computer Science or equivalent experience. 
"""


def process_resume_folder(folder_path, job_description, primary_skills=None, secondary_skills=None, 
                        primary_weight=40, secondary_weight=20, llm_weight=40, verbose=True):
    """
    Process all PDF resumes in a folder and rank them by weighted match score.
    
    Args:
        folder_path: Path to the folder containing resume PDFs
        job_description: The job description to match against
        primary_skills: List of primary skills for scoring
        secondary_skills: List of secondary skills for scoring
        primary_weight: Weight for primary skills score (0-100)
        secondary_weight: Weight for secondary skills score (0-100)
        llm_weight: Weight for LLM/AI score (0-100)
        verbose: If True, print progress messages to console
    
    Returns:
        list: List of processed resume results, or empty list if no files processed
    """
    # Normalize and expand the folder path
    folder_path = os.path.expanduser(folder_path)  # Expand ~ to home directory
    folder_path = os.path.abspath(folder_path)  # Convert to absolute path
    folder = Path(folder_path)
    
    if not folder.exists():
        if verbose:
            print(f"Error: Folder '{folder_path}' does not exist.")
        return []
    
    if not folder.is_dir():
        if verbose:
            print(f"Error: '{folder_path}' is not a directory.")
        return []
    
    # Use case-insensitive search for PDF files
    pdf_files = list(folder.glob("*.pdf")) + list(folder.glob("*.PDF"))
    # Remove duplicates
    pdf_files = list(set(pdf_files))
    
    if not pdf_files:
        if verbose:
            print(f"No PDF files found in '{folder_path}'.")
        return []
    
    if verbose:
        print(f"Found {len(pdf_files)} resume(s) to process.\n")
    
    results = []
    errors = []  # Track errors for reporting
    
    # Process each resume
    for idx, pdf_path in enumerate(pdf_files, 1):
        if verbose:
            print(f"[{idx}/{len(pdf_files)}] Processing: {pdf_path.name}")
        
        try:
            # Extract text from PDF
            resume_text = extract_text_from_pdf(str(pdf_path))
            if verbose:
                print(f"  Resume loaded. Length: {len(resume_text)} characters.")
            
            # Calculate skill-based scores
            primary_score = 0
            secondary_score = 0
            skill_score_data = None
            
            if primary_skills or secondary_skills:
                skill_score_data = skill_match_score(
                    resume_text,
                    primary_skills or [],
                    secondary_skills or []
                )
                primary_score = skill_score_data['primary_score']
                secondary_score = skill_score_data['secondary_score']
            
            # Screen the resume with LLM
            if verbose:
                print("  AI is analyzing the candidate... (this may take a few seconds)")
            result_json_string, llm_score = screen_resume(
                resume_text, 
                job_description,
                primary_skills,
                secondary_skills,
                verbose=verbose
            )
            
            # Parse JSON response
            clean_json = result_json_string.replace("```json", "").replace("```", "").strip()
            result_data = json.loads(clean_json)
            
            # Extract LLM's match_score from the response (this is the LLM's evaluation score)
            # Use the match_score from the parsed response as the authoritative LLM score
            llm_match_score_from_response = result_data.get('match_score', 0)
            
            # Convert to int if it's a string
            if isinstance(llm_match_score_from_response, str):
                # Remove any non-numeric characters and convert
                llm_match_score_from_response = ''.join(filter(str.isdigit, str(llm_match_score_from_response)))
                llm_match_score_from_response = int(llm_match_score_from_response) if llm_match_score_from_response else 0
            elif isinstance(llm_match_score_from_response, (int, float)):
                llm_match_score_from_response = int(llm_match_score_from_response)
            else:
                llm_match_score_from_response = 0
            
            # Use the LLM's match_score from the response as the llm_score
            # (This is what the LLM calculated based on the resume and JD)
            llm_score = max(0, min(100, llm_match_score_from_response))
            
            # If the earlier extraction failed but we have it from the response, use that
            if llm_score == 0 and llm_match_score_from_response > 0:
                llm_score = llm_match_score_from_response
            
            # Add resume filename to the result
            result_data['resume_file'] = pdf_path.name
            result_data['resume_path'] = str(pdf_path)
            
            # Ensure candidate_role is present (fallback if LLM didn't provide it)
            if 'candidate_role' not in result_data or not result_data.get('candidate_role'):
                result_data['candidate_role'] = 'Unknown'
            
            # ROLE MISMATCH PENALTY: Apply severe penalty if role doesn't match JD requirements
            candidate_role = result_data.get('candidate_role', 'Unknown').lower()
            jd_lower = job_description.lower()
            
            # Detect JD role type
            jd_is_developer = any(keyword in jd_lower for keyword in ['developer', 'software engineer', 'programmer', 'coder', 'engineer'])
            jd_is_tester = any(keyword in jd_lower for keyword in ['tester', 'qa engineer', 'quality assurance', 'test engineer', 'qa'])
            
            # Apply role mismatch penalty
            role_mismatch_penalty = False
            if jd_is_developer and ('tester' in candidate_role or 'qa' in candidate_role):
                # JD needs Developer but candidate is Tester - severe penalty
                if llm_score > 30:
                    if verbose:
                        print(f"  ⚠️ Role mismatch detected: JD requires Developer but candidate is {result_data.get('candidate_role')}. Applying penalty.")
                    llm_score = min(30, llm_score)  # Cap at 30
                    result_data['recommendation'] = 'Reject'
                    role_mismatch_penalty = True
            elif jd_is_tester and ('developer' in candidate_role or 'software engineer' in candidate_role):
                # JD needs Tester but candidate is Developer - severe penalty
                if llm_score > 30:
                    if verbose:
                        print(f"  ⚠️ Role mismatch detected: JD requires Tester but candidate is {result_data.get('candidate_role')}. Applying penalty.")
                    llm_score = min(30, llm_score)  # Cap at 30
                    result_data['recommendation'] = 'Reject'
                    role_mismatch_penalty = True
            elif jd_is_developer and candidate_role not in ['developer', 'software engineer', 'devops engineer', 'data engineer']:
                # JD needs Developer but candidate is non-developer (BA, PM, etc.) - moderate penalty
                if llm_score > 40 and candidate_role != 'unknown':
                    if verbose:
                        print(f"  ⚠️ Role mismatch detected: JD requires Developer but candidate is {result_data.get('candidate_role')}. Applying penalty.")
                    llm_score = min(40, llm_score)  # Cap at 40
                    role_mismatch_penalty = True
            
            # Store role mismatch flag for reference
            result_data['role_mismatch'] = role_mismatch_penalty
            
            # Store individual component scores
            result_data['primary_skill_score'] = primary_score
            result_data['secondary_skill_score'] = secondary_score
            result_data['llm_score'] = llm_score  # LLM's match_score from the response (after penalty)
            
            # Calculate weighted final score
            final_score = calculate_weighted_score(
                primary_score,
                secondary_score,
                llm_score,
                primary_weight,
                secondary_weight,
                llm_weight
            )
            
            result_data['match_score'] = int(final_score)
            
            # Add skill-based scoring details if available
            if skill_score_data:
                result_data['primary_matched'] = skill_score_data['primary_matched']
                result_data['secondary_matched'] = skill_score_data['secondary_matched']
                result_data['missing_primary_skills'] = skill_score_data['missing_primary']
                result_data['missing_secondary_skills'] = skill_score_data['missing_secondary']
                result_data['primary_match_ratio'] = f"{skill_score_data['primary_match_count']}/{skill_score_data['total_primary_skills']}"
                result_data['secondary_match_ratio'] = f"{skill_score_data['secondary_match_count']}/{skill_score_data['total_secondary_skills']}"
            
            # Store weights for reference
            result_data['scoring_weights'] = {
                'primary_weight': primary_weight,
                'secondary_weight': secondary_weight,
                'llm_weight': llm_weight
            }
            
            results.append(result_data)
            if verbose:
                print(f"  ✓ Completed. Score: {result_data['match_score']}/100\n")
            
        except Exception as e:
            error_msg = f"Error processing {pdf_path.name}: {str(e)}"
            errors.append(error_msg)
            if verbose:
                print(f"  ✗ {error_msg}\n")
            continue
    
    # Sort results by match_score (descending - highest score first)
    # Use a stable sort key: match_score (descending), then by candidate name for tie-breaking
    results.sort(key=lambda x: (-x.get('match_score', 0), x.get('candidate_name', '')))
    
    # Return errors along with results if not verbose (for dashboard reporting)
    # Always attach error info when not verbose so dashboard can display issues
    if not verbose:
        if errors:
            if results:
                # Store errors in first result
                results[0]['_processing_errors'] = errors
                results[0]['_total_files'] = len(pdf_files)
                results[0]['_successful'] = len(results)
                results[0]['_failed'] = len(errors)
            else:
                # If no results but we have errors, create a dummy result with error info
                # This way the dashboard knows what went wrong
                error_result = {
                    '_processing_errors': errors,
                    '_total_files': len(pdf_files),
                    '_successful': 0,
                    '_failed': len(errors),
                    '_error_summary': True
                }
                results.append(error_result)
        elif len(pdf_files) > 0 and len(results) == 0:
            # No errors tracked but no results - might be silent failures
            # Add a summary indicating processing completed but no results
            error_result = {
                '_processing_errors': ['All files processed but no results returned. Check for silent failures.'],
                '_total_files': len(pdf_files),
                '_successful': 0,
                '_failed': len(pdf_files),
                '_error_summary': True
            }
            results.append(error_result)
    
    # Display ranked results (only if verbose)
    if verbose:
        print("\n" + "="*80)
        print("RANKED RESULTS (Sorted by Match Score)")
        print("="*80 + "\n")
        
        for rank, result in enumerate(results, 1):
            print(f"Rank #{rank}")
            print(f"  Candidate: {result.get('candidate_name', 'Unknown')}")
            print(f"  Role: {result.get('candidate_role', 'Unknown')}")
            print(f"  Resume File: {result.get('resume_file', 'Unknown')}")
            print(f"  Match Score: {result.get('match_score')}/100")
            print(f"  Recommendation: {result.get('recommendation', 'Unknown').upper()}")
            print(f"  Key Strengths: {', '.join(result.get('key_strengths', []))}")
            print(f"  Missing Skills: {', '.join(result.get('missing_critical_skills', []))}")
            print(f"  Reasoning: {result.get('reasoning', 'N/A')}")
            print("-" * 80 + "\n")
    
    return results


if __name__ == "__main__":
    # Specify the folder containing resumes
    # You can modify this path or make it a command-line argument
    resumes_folder = input("Enter the path to the folder containing resumes (or press Enter for default): ").strip()
    
    if not resumes_folder:
        # Default folder - you can change this
        resumes_folder = "/home/thinkpalm/Documents/talentlens/resumes"
    
    # Process all resumes and rank them
    results = process_resume_folder(resumes_folder, job_description)

