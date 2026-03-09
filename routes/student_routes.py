
import logging

from fastapi import APIRouter, HTTPException, Depends, Form
from sqlalchemy.orm import Session
from models.StudentProgram import StudentProgramItem, StudentProgramsResponse
from models.StudentStatement import StudentStatementRequest, StudentStatementResponse, TransactionItem
from models.ExamTimetable import ExamTimetableRequest, ExamTimetableResponse, ExamTimetableItem
from models.StudentCurrentCourses import StudentCurrentCourseItem, StudentCurrentCoursesResponse
from models.StudentAccountBalance import StudentBalanceRequest, StudentBalanceResponse, StudentBalanceItem
from models.HelpDesk import HelpDeskRequest, HelpDeskResponse
from typing import Union
from models.StudentTranscript import StudentTranscriptRequest, StudentTranscriptResponse, StudentTranscriptResponseItem
from database import get_db
import httpx
import json

# Student Statement Router
student_router = APIRouter(prefix="/student", tags=["Student Info"])

EXTERNAL_API_STUDENT_STATEMENT_URL = "http://10.0.0.66:8082/pastel-usd/student-statement"
EXTERNAL_API_STUDENT_BALANCE_URL = "http://10.0.0.66:8082/pastel-usd/check-student-results-balance"


# Student balance Endpoint

@student_router.post("/pastel-usd/balance")
async def get_student_balance(request: StudentBalanceRequest) -> StudentBalanceResponse:
    """Proxy request to external student balance API and return the response."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(EXTERNAL_API_STUDENT_BALANCE_URL, json=request.dict())
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=502, detail=f"External API error: {str(e)}")

    data = response.json()

    # Expecting a balance-only response: {'balance': float, 'fbalance': float}
    if isinstance(data, dict) and 'balance' in data and 'fbalance' in data:
        return StudentBalanceResponse(account=StudentBalanceItem(balance=data['balance'], fbalance=data['fbalance']))
    else:
        raise HTTPException(status_code=502, detail="Unexpected external API response format for balance endpoint")

@student_router.post("/pastel-usd/statement")
async def get_student_statement(request: StudentStatementRequest) -> StudentStatementResponse:
    """Proxy request to external student statement API and return the response."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(EXTERNAL_API_STUDENT_STATEMENT_URL, json=request.dict())
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=502, detail=f"External API error: {str(e)}")

    data = response.json()

    # Handle multiple response formats:
    # 1. Balance-only response: {'balance': float, 'fbalance': float}
    # 2. Transaction list: [{ Transaction items }]
    # 3. Wrapped response: {'transactions': [...]} or {'data': [...]}
    
    data_list = []
    
    if isinstance(data, dict):
        # Check if it's a balance-only response (no transaction data)
        if 'balance' in data and 'transactions' not in data and 'data' not in data:
            # Return empty transactions for now - balance endpoint doesn't have transaction details
            return StudentStatementResponse(account_statement=[])
        
        # Check for wrapped transaction lists
        if 'account_statement' in data:
            data_list = data['account_statement']
        elif 'data' in data:
            data_list = data['data']
        else:
            # Try to find first list value in the dict
            lists = [v for v in data.values() if isinstance(v, list)]
            data_list = lists[0] if lists else []
    elif isinstance(data, list):
        data_list = data
    else:
        raise HTTPException(status_code=502, detail="Unexpected external API response format")

    account_statement = []
    for item in data_list:
        if isinstance(item, str):
            # Parse stringified JSON items
            try:
                item_obj = json.loads(item)
            except json.JSONDecodeError:
                raise HTTPException(status_code=502, detail="Failed to parse transaction item from external API")
        elif isinstance(item, dict):
            item_obj = item
        else:
            raise HTTPException(status_code=502, detail="Invalid transaction item type from external API")

        try:
            account_statement.append(TransactionItem(**item_obj))
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Invalid transaction structure: {e}")

    return StudentStatementResponse(account_statement=account_statement)

# Exam Timetable Router
 

@student_router.post("/exam-timetable", response_model=ExamTimetableResponse)
async def get_exam_timetable(
    studentcode: str = Form(...),
    db: Session = Depends(get_db)
):
    """Get exam timetable for a student from the database."""
    from sqlalchemy import text
    query = text("SELECT studentcode,subject_code,examdate,session,(mat_exam_timetable.subject_decription) as sub_decription" \
    " FROM aris.mat_exam_timetable WHERE studentcode = :studentcode")
    result = db.execute(query, {"studentcode": studentcode})
    rows = result.fetchall()
    timetable = []
    for row in rows:
        mapping = row._mapping if hasattr(row, '_mapping') else dict(row)
        timetable.append(ExamTimetableItem(
            studentcode=mapping.get('studentcode', ''),
            subject_code=mapping.get('subject_code', ''),
            examdate=mapping.get('examdate', ''),
            session=mapping.get('session', ''),
            subject_description=mapping.get('sub_decription', 'N/A')
        ))
   
    return ExamTimetableResponse(timetable=timetable)

# Student Current Courses Endpoint
@student_router.post("/current-courses", response_model=StudentCurrentCoursesResponse)
async def get_student_current_courses(
    studentcode: str = Form(...),
    academicyear: str = Form(None),
    db: Session = Depends(get_db)
):
    """Get current courses for a student from the database.

    If `academicyear` is not provided the query will not filter on shortname.
    """
    from sqlalchemy import text

    base_query = '''
        SELECT 
            c.id as course_id,
            c.shortname,
            c.fullname,
            c.startdate as startdate
        FROM vst_course c
        JOIN (
                SELECT DISTINCT e.courseid
                FROM vst_enrol e
                JOIN vst_user_enrolments ue 
                    ON ue.enrolid = e.id
                WHERE ue.userid in (SELECT id FROM public.vst_user where username ilike :username)
                  AND ue.status = 0
                  AND e.status = 0
                  AND ue.timestart < EXTRACT(EPOCH FROM NOW())
                  AND (ue.timeend = 0 OR ue.timeend > EXTRACT(EPOCH FROM NOW()))
             ) en ON en.courseid = c.id
        LEFT JOIN vst_context ctx 
               ON ctx.instanceid = c.id 
              AND ctx.contextlevel = 50
        WHERE c.id <> 1'''

    params = {"username": f"{studentcode}%"}

    if academicyear:
        # Extract last two digits from academicyear input
        shortname_digits = academicyear.strip()[-2:] if len(academicyear.strip()) >= 2 else academicyear.strip()
        base_query += ' and c.shortname like :shortname'
        params["shortname"] = f"%{shortname_digits}"

    base_query += '\n        ORDER BY c.sortorder;'
    query = text(base_query)
    result = db.execute(query, params)
    rows = result.fetchall()
    courses = []
    for row in rows:
        mapping = row._mapping if hasattr(row, '_mapping') else dict(row)
        courses.append(StudentCurrentCourseItem(
            id=str(mapping.get('course_id', '')),
            shortname=mapping.get('shortname', ''),
            fullname=mapping.get('fullname', ''),
            startdate=str(mapping.get('startdate', ''))
        ))
    return StudentCurrentCoursesResponse(courses=courses)



 
# Student Current Courses Endpoint
@student_router.post("/program", response_model=StudentProgramsResponse)
async def get_student_program(  
    studentcode: str = Form(...),
    db: Session = Depends(get_db)
):
    """Get student program details from the database."""
    from sqlalchemy import text

    query = text('''
        SELECT vup.userid,
    vup.username,
    vup.degree,
    vup.region,
    vup.nationalid,
    vup.gender,
    vup.dod,
    vup.nationality,
    vup.faculty,
    vup.intake,
    vup.studydescription,
    vup.status_id,
    vup.degree_class as degree_class,
    vup.studentmobile as studentmobile
   FROM aris.vst_user_program vup
   where vup.userid in (SELECT id FROM public.vst_user
where username ilike :username) order by status_id asc limit 1 
''')   

    result = db.execute(query, {"username": f"{studentcode}%"})
    rows = result.fetchall()
    programs = []
    for row in rows:
        mapping = row._mapping if hasattr(row, '_mapping') else dict(row)
        programs.append(StudentProgramItem(
            userid=mapping.get('userid', ''),
            shortname=mapping.get('shortname', ''),
            region=mapping.get('region', ''),
            nationalid=mapping.get('nationalid', ''),
            gender=mapping.get('gender', ''),
            dod=str(mapping.get('dod', '')),
            nationality=mapping.get('nationality', ''),
            faculty=mapping.get('faculty', ''),
            intake=mapping.get('intake', 0),
            studydesciption=mapping.get('studydescription', ''),
            status_id=mapping.get('status_id', 0),
            degree=mapping.get('degree', ''),
            degree_class=mapping.get('degree_class', 0),
            studentmobile=mapping.get('studentmobile', '')
        ))
    return StudentProgramsResponse(programs=programs)



# Help Desk Endpoint (Feature to be added later)
@student_router.post("/help-desk")
async def submit_help_desk(request: HelpDeskRequest) -> HelpDeskResponse:
    """Submit help desk ticket - feature coming soon."""
    return HelpDeskResponse(
        status="not_implemented",
        message="Help desk feature is coming soon. Your request has been received but not processed yet."
    )

# Student Transcript Endpoint (Feature to be added later)
@student_router.post("/transcript") 
async def get_student_transcript(request: StudentTranscriptRequest,
                                 db: Session = Depends(get_db)) -> Union[StudentTranscriptResponse, StudentTranscriptResponseItem]:

    from sqlalchemy import text

    """Check if the student has any outstanding balance to be paid first."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(EXTERNAL_API_STUDENT_BALANCE_URL, json=request.dict())
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=502, detail=f"External API error: {str(e)}")

    # Handle empty or invalid JSON response
    try:
        data = response.json()
    except (json.JSONDecodeError, ValueError) as e:
        # If JSON parsing fails, assume no balance data available
        data = {"balance": 0.0, "fbalance": 0.0}

    query_program = text('''SELECT * FROM aris.mat_user_program_all where userid::text in (SELECT id::text FROM public.vst_user
where username ilike :username)  order by status_id asc limit 1''')

     # Expecting a balance-only response: {'balance': float, 'fbalance': float}
    if isinstance(data, dict) and 'balance' in data and 'fbalance' in data:

        #check if student is exempted from balance check (e.g. if they are a staff member or have a specific code)
        query_exempt = text('''SELECT * FROM aris.results_exemption WHERE userid::text in (SELECT id::text FROM public.vst_user
where username ilike :username)''')

        query_results_supression = text('''SELECT * FROM aris.suppress_results where PIN=:studentcode limit 1''')

 
        result_exempt = db.execute(query_exempt, {"username": f"{request.studentcode}%"})
        rows_exempt = result_exempt.fetchall()

        result_program = db.execute(query_program, {"username": f"{request.studentcode}%"})
        rows_program = result_program.fetchone()

        result_suppression = db.execute(query_results_supression, {"studentcode": f"{request.studentcode}%"})
        rows_suppression = result_suppression.fetchone()

        degree_program = rows_program.degree if rows_program and hasattr(rows_program, 'degree') else 'N/A'


       
        allow_access = False
        if rows_exempt:
            # If student is exempted, skip balance check
            allow_access = True
        elif rows_program and hasattr(rows_program, 'degree') and rows_program.degree == "AFFILIATE COLLEGE":
            # If student is affiliate college, allow access
            allow_access = True

        elif rows_suppression:
            # If student has results suppression, deny access
            return StudentTranscriptResponse(
                status="results_suppressed",
                message="Your results are currently suppressed. Contact Academic Registry to verify if you have any pending issues."
            )
        else:
            # Check if balance shows debt (positive values mean owing money)
            if data['fbalance'] > 0.49:
                return StudentTranscriptResponse(
                    status="outstanding balance",
                    message=f"You have outstanding balances: Overall Balance: {data['fbalance']}. Please clear your balance to view transcript."
                )
            allow_access = True

        if allow_access:
            """Get student transcript - feature coming soon."""
           
            # 1. Fetch the distinct transcript sessions
            query_sessions = text("""
            SELECT distinct academicyear_year, part_number, academicyear, session 
             FROM aris.mat_transcript 
             WHERE studentcode = :username AND studycode = :sdegree1 
             GROUP BY academicyear_year, academicyear, part_number, session
             """)
            result = db.execute(query_sessions, {"username": request.studentcode, "sdegree1": degree_program})
            sessions = result.mappings().fetchone()     
            
            # Check if no transcript sessions found
            if not sessions:
                return StudentTranscriptResponse(
                    status="no_transcript",
                    message="No transcript records found for this student."
                )

            transcript_data = []
            overall_status = "PENDING"
            degree_class = "PENDING"

            session_info = {
                "title": f"{sessions['session']}-{sessions['academicyear_year']} EXAMINATION RESULTS (SESSIONAL)".upper(),
                "academic_year": sessions['academicyear_year'],
                "session_name": sessions['session'],
                "results": [],
                "decision": ""
                }
            transcript_data.append(session_info)

         

            # 2. Fetch results for this specific session
            query_results = text("""
            SELECT * FROM aris.mat_transcript 
            WHERE studentcode = :username 
            AND academicyear_year = :year 
            AND part_number = :part 
            AND session = :session 
            AND studycode = :sdegree1
             """)
            resultsb = db.execute(query_results, {"username": request.studentcode, "sdegree1": degree_program, 'year': sessions['academicyear_year'], 'part': sessions['part_number'], 'session': sessions['session']})
            records = resultsb.mappings().fetchall()
            
            # Check if no results found for this session
            if not records:
                # Still return the session info but with empty results
                transcript_data.append(session_info)
            else:
                for record in records:
                    session_info["results"].append({
                        "course_code": record.get('subjectcode', '').upper(),
                        "course_description": record.get('subjectdescription', '').upper(),
                        "symbol": record.get('passed', '').upper(),
                        "remark": record.get('code', '').upper()
                    })
                # These are usually consistent across the session/study plan
                session_info["decision"] = record.get('decision', '').upper()
                overall_status = record.get('studyplan_status', 'PENDING').upper()
                degree_class = record.get('degreeclass', 'PENDING').upper()
                
                transcript_data.append(session_info)

            # 3. Create the final Response Object
            response_payload = {
                "transcripts": transcript_data,
                "overall_decision": overall_status,
                "degree_classification": degree_class
            }

            # Return the StudentTranscriptResponse object
            return StudentTranscriptResponseItem(
                transcripts=response_payload["transcripts"],
                overall_decision=response_payload["overall_decision"],
                degree_classification=response_payload["degree_classification"]
            )
          

    
    # If balance data is not in expected format, reject the request
    #return StudentTranscriptResponse(
    #    status="error",
    #    message="Unable to verify student account balance. Please try again later."
    #)

