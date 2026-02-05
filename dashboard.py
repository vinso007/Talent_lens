import streamlit as st
import pandas as pd
import plotly.express as px
import os
from pathlib import Path
from demo import process_resume_folder, job_description
import time

# Page configuration
# Use emoji icon (works in Docker) or check for local icon file
import os
icon_path = "/home/thinkpalm/Downloads/rr.png"
if os.path.exists(icon_path):
    st.set_page_config(
        page_title="Talent Lens Dashboard",
        page_icon=icon_path,
        layout="wide",
        initial_sidebar_state="expanded"
    )
else:
    st.set_page_config(
        page_title="Talent Lens Dashboard",
        page_icon="👥",
        layout="wide",
        initial_sidebar_state="expanded"
    )

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .stProgress > div > div > div > div {
        background-color: #1f77b4;
    }
    </style>
""", unsafe_allow_html=True)

# Title
st.markdown(
    """
    <div style="display: flex; align-items: center; gap: 12px;">
        <img src="file:///home/thinkpalm/Downloads/rr.png" width="45">
        <h1 class="main-header">Talent Lens Dashboard</h1>
    </div>
    """,
    unsafe_allow_html=True
)

# Network Access Information (for Docker/remote access)
import socket
try:
    # Get hostname and local IP
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    
    # Try to get the actual network IP (not localhost)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Connect to a remote address (doesn't actually send data)
        s.connect(('8.8.8.8', 80))
        network_ip = s.getsockname()[0]
    except Exception:
        network_ip = local_ip
    finally:
        s.close()
    
    # Show network access info in an expandable section
    with st.expander("🌐 Network Access - Access from Other Devices", expanded=False):
        st.markdown("**Access this dashboard from other devices on your network:**")
        st.code(f"http://{network_ip}:8501", language=None)
        st.markdown("**Or from this device:**")
        st.code("http://localhost:8501", language=None)
        st.info("💡 Make sure devices are on the same network. If firewall blocks access, allow port 8501.")
except Exception:
    pass  # Silently fail if network detection doesn't work



# Sidebar for configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Job Description
    st.subheader("Job Description")
    jd_input = st.text_area(
        "Edit Job Description:",
        value=job_description,
        height=200,
        help="Modify the job description to match your requirements"
    )
    
    st.markdown("---")
    
    # Skills Configuration
    st.subheader("🎯 Skills Configuration")
    st.markdown("**Primary Skills**")
    primary_skills_input = st.text_area(
        "Enter primary skills (comma-separated):",
        value="Java, Spring Boot, Microservices",
        height=80,
        help="Enter must-have skills separated by commas."
    )
    
    st.markdown("**Secondary Skills**")
    secondary_skills_input = st.text_area(
        "Enter secondary skills (comma-separated):",
        value="Docker, Kubernetes, AWS",
        height=80,
        help="Enter nice-to-have skills separated by commas."
    )
    
    # Parse skills
    primary_skills = [s.strip() for s in primary_skills_input.split(',') if s.strip()] if primary_skills_input else []
    secondary_skills = [s.strip() for s in secondary_skills_input.split(',') if s.strip()] if secondary_skills_input else []
    
    st.markdown("---")
    
    # Weight Configuration
    st.subheader("⚖️ Scoring Weights")
    st.markdown("Configure how much each component contributes to the final score (must sum to 100)")
    
    col_w1, col_w2, col_w3 = st.columns(3)
    
    with col_w1:
        primary_weight = st.number_input(
            "Primary Skills Weight",
            min_value=0,
            max_value=100,
            value=40,
            step=5,
            help="Weight for primary skills score (0-100)"
        )
    
    with col_w2:
        secondary_weight = st.number_input(
            "Secondary Skills Weight",
            min_value=0,
            max_value=100,
            value=20,
            step=5,
            help="Weight for secondary skills score (0-100)"
        )
    
    with col_w3:
        llm_weight = st.number_input(
            "LLM/AI Score Weight",
            min_value=0,
            max_value=100,
            value=40,
            step=5,
            help="Weight for LLM-generated score (0-100)"
        )
    
    # Validate weights
    total_weight = primary_weight + secondary_weight + llm_weight
    if total_weight != 100:
        st.warning(f"⚠️ Weights sum to {total_weight}%. They should sum to 100% for proper scoring.")
    else:
        st.success(f"✅ Weights configured: Primary ({primary_weight}%), Secondary ({secondary_weight}%), LLM ({llm_weight}%)")
    
    st.markdown("---")
    
    # Folder path input
    st.subheader("Resume Folder")
    
    # Detect if running in Docker and set appropriate default path
    # In Docker, host paths are mounted at /host/documents
    is_docker = os.path.exists('/.dockerenv') or os.path.exists('/host/documents')
    
    if is_docker:
        # Running in Docker - use mounted volume path
        default_folder = "/host/documents/talentlens/resumes"
        help_text = "Path inside container. Host /home/thinkpalm/Documents is mounted at /host/documents"
    else:
        # Running locally
        default_folder = "/home/thinkpalm/Documents/talentlens/resumes"
        help_text = "Path to the folder containing PDF resumes"
    
    folder_path = st.text_input(
        "Enter folder path containing resumes:",
        value=default_folder,
        help=help_text
    )
    
    # Show Docker-specific instructions
    if is_docker:
        st.info("🐳 **Docker Mode**: Use paths like `/host/documents/your-folder` to access files from your host machine.")
    
    # Process button
    process_button = st.button("🚀 Process Resumes", type="primary", use_container_width=True)
    
    st.markdown("---")
    st.markdown("### 📝 Instructions")
    
    # Detect if running in Docker
    is_docker = os.path.exists('/.dockerenv') or os.path.exists('/host/documents')
    
    if is_docker:
        st.markdown("""
        **🐳 Docker Mode:**
        1. Use `/host/documents/your-folder` to access files from your host machine
        2. Example: `/host/documents/talentlens/resumes` maps to `/home/thinkpalm/Documents/talentlens/resumes` on host
        3. Review/edit the job description if needed
        4. Click 'Process Resumes' to analyze all resumes
        5. View the ranked results in the dashboard
        """)
        
        # Show available mounted directories
        if os.path.exists('/host/documents'):
            with st.expander("📂 Available Mounted Directories", expanded=False):
                try:
                    host_docs = Path('/host/documents')
                    if host_docs.exists():
                        st.write("**Mounted at `/host/documents`:**")
                        # List some common subdirectories
                        common_dirs = ['talentlens', 'Resume_parcer_pdf', 'resumes']
                        for dir_name in common_dirs:
                            test_path = host_docs / dir_name
                            if test_path.exists():
                                st.write(f"  ✅ `/host/documents/{dir_name}`")
                except Exception as e:
                    st.write(f"Could not list directories: {e}")
    else:
        st.markdown("""
        1. Enter the folder path containing PDF resumes
        2. Review/edit the job description if needed
        3. Click 'Process Resumes' to analyze all resumes
        4. View the ranked results in the dashboard
        """)

# Main content area
if process_button:
    if not folder_path or not folder_path.strip():
        st.error("❌ Please enter a folder path.")
    else:
        # Parse skills
        primary_skills = [s.strip() for s in primary_skills_input.split(',') if s.strip()] if primary_skills_input else []
        secondary_skills = [s.strip() for s in secondary_skills_input.split(',') if s.strip()] if secondary_skills_input else []
        
        # Process resumes - let the function handle path normalization
        try:
            with st.spinner("🔄 Processing resumes... This may take a few minutes."):
                # Show the path being used (for debugging)
                expanded_path = os.path.expanduser(folder_path.strip())
                absolute_path = os.path.abspath(expanded_path)
                st.info(f"📁 Processing folder: `{absolute_path}`")
                
                # Process resumes (verbose=False to suppress console output)
                # The function will handle path normalization and validation
                results = process_resume_folder(
                    folder_path.strip(),  # Pass the path as-is, function will normalize it
                    jd_input, 
                    primary_skills=primary_skills if primary_skills else None,
                    secondary_skills=secondary_skills if secondary_skills else None,
                    primary_weight=primary_weight,
                    secondary_weight=secondary_weight,
                    llm_weight=llm_weight,
                    verbose=False
                )
                
                if results is None:
                    st.error("❌ Error processing resumes. The function returned None. Please check the folder path and try again.")
                elif len(results) == 0:
                    # Empty results - no files processed
                    st.warning("⚠️ No PDF files were processed. Please ensure:")
                    st.warning("   - The folder path is correct")
                    st.warning("   - The folder contains PDF files (.pdf extension)")
                    st.warning(f"   - Checked path: `{absolute_path}`")
                    
                    # Diagnostic: Check what files are actually in the folder
                    try:
                        folder_path_obj = Path(absolute_path)
                        if folder_path_obj.exists() and folder_path_obj.is_dir():
                            all_files = list(folder_path_obj.iterdir())
                            pdf_files = [f for f in all_files if f.suffix.lower() == '.pdf']
                            other_files = [f for f in all_files if f.is_file() and f.suffix.lower() != '.pdf']
                            
                            with st.expander("🔍 Folder Contents Diagnostic", expanded=True):
                                st.write(f"**Total files found:** {len(all_files)}")
                                st.write(f"**PDF files (.pdf):** {len(pdf_files)}")
                                if pdf_files:
                                    st.write("**PDF files detected:**")
                                    for pdf in pdf_files[:10]:  # Show first 10
                                        st.write(f"  - {pdf.name}")
                                    if len(pdf_files) > 10:
                                        st.write(f"  ... and {len(pdf_files) - 10} more")
                                    
                                    st.error("⚠️ **Issue Detected:** PDF files are found but not being processed.")
                                    st.info("💡 **Possible causes:**")
                                    st.info("   1. PDF files may be corrupted or password-protected")
                                    st.info("   2. There may be permission issues reading the files")
                                    st.info("   3. The PDF parsing library may be encountering errors")
                                    st.info("   4. LLM API connection issues (check Ollama server)")
                                    st.info("   5. Check the terminal/console for detailed error messages")
                                
                                if other_files:
                                    st.write(f"**Other files (non-PDF):** {len(other_files)}")
                                    st.write("**Sample files:**")
                                    for f in other_files[:5]:  # Show first 5
                                        st.write(f"  - {f.name} ({f.suffix})")
                                    
                                    # Check for common resume file extensions
                                    common_extensions = ['.doc', '.docx', '.txt', '.rtf']
                                    has_common = [f for f in other_files if f.suffix.lower() in common_extensions]
                                    if has_common:
                                        st.info(f"💡 Found {len(has_common)} file(s) with common resume extensions (.doc, .docx, .txt, .rtf). Please convert them to PDF format.")
                    except Exception as diag_error:
                        st.error(f"Could not read folder contents: {diag_error}")
                else:
                    # Check if results contain error information (all files failed)
                    first_result = results[0] if results else None
                    if first_result and first_result.get('_error_summary'):
                        # This is an error summary, not actual results
                        errors = first_result.get('_processing_errors', [])
                        total_files = first_result.get('_total_files', 0)
                        successful = first_result.get('_successful', 0)
                        failed = first_result.get('_failed', 0)
                        
                        st.error(f"❌ Processing failed for all {total_files} file(s).")
                        st.warning(f"**Summary:** {successful} successful, {failed} failed")
                        
                        with st.expander("🔍 View Processing Errors", expanded=True):
                            st.write("**Errors encountered during processing:**")
                            for error in errors[:10]:  # Show first 10 errors
                                st.write(f"  - {error}")
                            if len(errors) > 10:
                                st.write(f"  ... and {len(errors) - 10} more errors")
                            
                            st.info("💡 **Troubleshooting:**")
                            st.info("   1. Check if Ollama server is running at http://192.168.2.36:2255")
                            st.info("   2. Verify PDF files are not corrupted or password-protected")
                            st.info("   3. Check file permissions")
                            st.info("   4. Try processing with verbose=True in terminal to see detailed errors")
                    else:
                        # Remove error metadata from results before storing
                        clean_results = []
                        for result in results:
                            if not result.get('_error_summary'):
                                # Remove internal error tracking fields
                                result.pop('_processing_errors', None)
                                result.pop('_total_files', None)
                                result.pop('_successful', None)
                                result.pop('_failed', None)
                                clean_results.append(result)
                        
                        # Show error summary if there were some errors but also some successes
                        if first_result and first_result.get('_processing_errors'):
                            errors = first_result.get('_processing_errors', [])
                            total = first_result.get('_total_files', 0)
                            successful = len(clean_results)
                            failed = first_result.get('_failed', 0)
                            
                            if failed > 0:
                                st.warning(f"⚠️ Processed {successful} out of {total} resume(s). {failed} file(s) had errors.")
                                with st.expander("🔍 View Errors", expanded=False):
                                    for error in errors[:5]:
                                        st.write(f"  - {error}")
                                    if len(errors) > 5:
                                        st.write(f"  ... and {len(errors) - 5} more")
                        
                        # Ensure clean results are sorted by match_score (descending)
                        clean_results.sort(key=lambda x: (-x.get('match_score', 0), x.get('candidate_name', '')))
                        
                        # Store clean results
                        st.session_state['results'] = clean_results
                        st.session_state['primary_skills'] = primary_skills
                        st.session_state['secondary_skills'] = secondary_skills
                        st.session_state['primary_weight'] = primary_weight
                        st.session_state['secondary_weight'] = secondary_weight
                        st.session_state['llm_weight'] = llm_weight
                        st.session_state['processed'] = True
                        st.success(f"✅ Successfully processed {len(clean_results)} resume(s)!")
                        st.rerun()
        except Exception as e:
            st.error(f"❌ Error processing resumes: {str(e)}")
            st.exception(e)  # Show full error traceback for debugging

# Display dashboard if results exist
if 'results' in st.session_state and st.session_state.get('processed', False):
    results = st.session_state['results']
    
    # Ensure results are sorted by match_score (descending - highest first)
    # Use same sorting logic as terminal: match_score descending, then candidate name for consistency
    # This ensures consistent ranking between terminal and dashboard
    results = sorted(results, key=lambda x: (-x.get('match_score', 0), x.get('candidate_name', '')))
    
    # Scoring Mechanism Info
    with st.expander("📊 Scoring Mechanism", expanded=False):
        st.subheader("Weighted Scoring System")
        
        primary_weight = st.session_state.get('primary_weight', 40)
        secondary_weight = st.session_state.get('secondary_weight', 20)
        llm_weight = st.session_state.get('llm_weight', 40)
        
        st.markdown(f"""
        **Final Score Formula:**
        ```
        Final Score = (Primary Skills Score × {primary_weight}%) 
                    + (Secondary Skills Score × {secondary_weight}%) 
                    + (LLM Score × {llm_weight}%)
        ```
        """)
        
        col_score1, col_score2, col_score3 = st.columns(3)
        
        with col_score1:
            st.markdown(f"**Primary Skills** ({primary_weight}% weight)")
            primary_skills_list = st.session_state.get('primary_skills', [])
            if primary_skills_list:
                st.write(f"- {len(primary_skills_list)} skill(s)")
                st.write(f"- Score: % of skills matched (0-100)")
                st.write(f"- Skills: {', '.join(primary_skills_list[:5])}")
                if len(primary_skills_list) > 5:
                    st.write(f"- ... and {len(primary_skills_list) - 5} more")
            else:
                st.write("- No primary skills defined")
        
        with col_score2:
            st.markdown(f"**Secondary Skills** ({secondary_weight}% weight)")
            secondary_skills_list = st.session_state.get('secondary_skills', [])
            if secondary_skills_list:
                st.write(f"- {len(secondary_skills_list)} skill(s)")
                st.write(f"- Score: % of skills matched (0-100)")
                st.write(f"- Skills: {', '.join(secondary_skills_list[:5])}")
                if len(secondary_skills_list) > 5:
                    st.write(f"- ... and {len(secondary_skills_list) - 5} more")
            else:
                st.write("- No secondary skills defined")
        
        with col_score3:
            st.markdown(f"**LLM/AI Analysis** ({llm_weight}% weight)")
            st.write("- AI evaluates resume against JD")
            st.write("- Considers experience, projects, fit")
            st.write("- Score: 0-100 based on AI assessment")
        
        st.info("💡 **How it works**: Each component (Primary Skills, Secondary Skills, LLM) is scored 0-100. The final score is a weighted average based on your configured weights.")
    
    # Overview Metrics
    st.header("📈 Overview Metrics")
    col1, col2, col3, col4 = st.columns(4)
    
    total_candidates = len(results)
    avg_score = sum(r['match_score'] for r in results) / total_candidates if total_candidates > 0 else 0
    interview_count = sum(1 for r in results if r.get('recommendation', '').lower() == 'interview')
    top_score = max((r['match_score'] for r in results), default=0)
    
    with col1:
        st.metric("Total Candidates", total_candidates)
    with col2:
        st.metric("Average Score", f"{avg_score:.1f}/100")
    with col3:
        st.metric("Recommended for Interview", interview_count)
    with col4:
        st.metric("Highest Score", f"{top_score}/100")


    # Ranked Results Table
    st.header("🏆 Ranked Results")
    
    # Filter options
    col_filter1, col_filter2, col_filter3 = st.columns(3)
    with col_filter1:
        min_score = st.slider("Minimum Score Filter", 0, 100, 0, key="min_score")
    with col_filter2:
        show_only_interview = st.checkbox("Show only 'Interview' recommendations", key="filter_interview")
    with col_filter3:
        # Get unique roles from results
        unique_roles = sorted(set(r.get('candidate_role', 'Unknown') for r in results))
        selected_role = st.selectbox("Filter by Role", ["All"] + unique_roles, key="filter_role")
    
    # Filter results
    filtered_results = results
    if min_score > 0:
        filtered_results = [r for r in filtered_results if r['match_score'] >= min_score]
    if show_only_interview:
        filtered_results = [r for r in filtered_results if r.get('recommendation', '').lower() == 'interview']
    if selected_role != "All":
        filtered_results = [r for r in filtered_results if r.get('candidate_role', 'Unknown') == selected_role]
    
    # Display table
    if filtered_results:
        # Create DataFrame for table
        table_data = []
        for idx, result in enumerate(filtered_results, 1):
            # Format key strengths as comma-separated string
            strengths = result.get('key_strengths', [])
            strengths_str = ', '.join(strengths) if strengths else 'None'
            
            # Format missing skills as comma-separated string
            missing_skills = result.get('missing_critical_skills', [])
            missing_skills_str = ', '.join(missing_skills) if missing_skills else 'None'
            
            # Add skill match info if available
            skill_info = ""
            if result.get('primary_match_ratio'):
                skill_info = f"Primary: {result.get('primary_match_ratio', 'N/A')}"
                if result.get('secondary_match_ratio'):
                    skill_info += f" | Secondary: {result.get('secondary_match_ratio', 'N/A')}"
            
            table_data.append({
                'Rank': idx,
                'Candidate Name': result.get('candidate_name', 'Unknown'),
                'Role': result.get('candidate_role', 'Unknown'),
                'Resume File': result.get('resume_file', 'Unknown'),
                'Match Score': result.get('match_score', 0),
                'Skill Match': skill_info if skill_info else 'N/A',
                'Recommendation': result.get('recommendation', 'Unknown').upper(),
                'Key Strengths': strengths_str,
                'Missing Critical Skills': missing_skills_str,
                'Reasoning': result.get('reasoning', 'N/A')
            })
        
        df_table = pd.DataFrame(table_data)
        st.dataframe(df_table, use_container_width=True, hide_index=True)
        
        # Detailed view with expanders
        st.subheader("📋 Detailed Candidate Information")
        
        for idx, result in enumerate(filtered_results, 1):
            with st.expander(f"Rank #{idx}: {result.get('candidate_name', 'Unknown')} - Score: {result.get('match_score', 0)}/100"):
                col_detail1, col_detail2 = st.columns(2)
                
                with col_detail1:
                    st.write(f"**Resume File:** {result.get('resume_file', 'Unknown')}")
                    st.write(f"**Role:** {result.get('candidate_role', 'Unknown')}")
                    st.write(f"**Match Score:** {result.get('match_score', 0)}/100")
                    st.write(f"**Recommendation:** {result.get('recommendation', 'Unknown').upper()}")
                    
                    # Show weighted scoring breakdown
                    st.markdown("---")
                    st.write("**Score Breakdown:**")
                    
                    primary_skill_score = result.get('primary_skill_score', 0)
                    secondary_skill_score = result.get('secondary_skill_score', 0)
                    llm_score = result.get('llm_score', 0)
                    final_score = result.get('match_score', 0)
                    
                    weights = result.get('scoring_weights', {})
                    p_weight = weights.get('primary_weight', 40)
                    s_weight = weights.get('secondary_weight', 20)
                    l_weight = weights.get('llm_weight', 40)
                    
                    st.write(f"- **Primary Skills**: {primary_skill_score:.1f}/100 (weight: {p_weight}%)")
                    st.write(f"- **Secondary Skills**: {secondary_skill_score:.1f}/100 (weight: {s_weight}%)")
                    st.write(f"- **LLM Score**: {llm_score:.1f}/100 (weight: {l_weight}%)")
                    st.write(f"- **Final Weighted Score**: {final_score}/100")
                    
                    # Show calculation
                    weighted_primary = (primary_skill_score * p_weight) / 100
                    weighted_secondary = (secondary_skill_score * s_weight) / 100
                    weighted_llm = (llm_score * l_weight) / 100
                    st.caption(f"Calculation: ({primary_skill_score:.1f}×{p_weight}%) + ({secondary_skill_score:.1f}×{s_weight}%) + ({llm_score:.1f}×{l_weight}%) = {final_score}")
                    
                    if result.get('primary_matched') or result.get('secondary_matched'):
                        st.markdown("---")
                        st.write("**Matched Skills:**")
                        if result.get('primary_matched'):
                            st.write(f"- Primary: {', '.join(result.get('primary_matched', []))}")
                        if result.get('secondary_matched'):
                            st.write(f"- Secondary: {', '.join(result.get('secondary_matched', []))}")
                        
                        if result.get('missing_primary_skills') or result.get('missing_secondary_skills'):
                            st.write("**Missing Skills:**")
                            if result.get('missing_primary_skills'):
                                st.write(f"- Primary: {', '.join(result.get('missing_primary_skills', []))}")
                            if result.get('missing_secondary_skills'):
                                st.write(f"- Secondary: {', '.join(result.get('missing_secondary_skills', []))}")
                
                with col_detail2:
                    st.write("**Key Strengths:**")
                    strengths = result.get('key_strengths', [])
                    if strengths:
                        for strength in strengths:
                            st.write(f"  ✓ {strength}")
                    else:
                        st.write("  None listed")
                
                st.write("**Missing Critical Skills:**")
                missing_skills = result.get('missing_critical_skills', [])
                if missing_skills:
                    for skill in missing_skills:
                        st.write(f"  ✗ {skill}")
                else:
                    st.write("  None")
                
                st.write("**Reasoning:**")
                st.info(result.get('reasoning', 'N/A'))
    else:
        st.warning("No candidates match the current filters.")
    
    # Export option
    st.markdown("---")
    st.header("💾 Export Results")
    
    if st.button("📥 Export to CSV"):
        export_df = pd.DataFrame(results)
        csv = export_df.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"resume_rankings_{int(time.time())}.csv",
            mime="text/csv"
        )

else:
    # Welcome screen
    st.info("👈 Please configure the settings in the sidebar and click 'Process Resumes' to begin.")
    
    # Show example layout
    st.markdown("""
    ### 🎯 Dashboard Features:
    - **Overview Metrics**: Total candidates, average score, recommendations
    - **Visualizations**: Bar charts and pie charts for score distribution
    - **Ranked Results Table**: Sortable and filterable candidate list
    - **Detailed View**: Expandable cards with full candidate information
    - **Export Functionality**: Download results as CSV
    """)

