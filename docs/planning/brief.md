```json
{
  "overview": {
    "project_name": "회의실 예약 서비스",
    "team_name": "오르빗팀",
    "team_members": [
      "김하나",
      "이두리"
    ],
    "written_on": "2026-12-03",
    "summary": "직원이 빈 회의실을 바로 찾아 예약하게 해서 중복 예약을 없앤다."
  },
  "user_problem": {
    "target_users": "회의실을 쓰는 사내 직원",
    "usage_context": "회의를 잡기 전에 빈 회의실과 시간을 찾을 때",
    "current_method": "공유 엑셀 파일에 예약 내용을 직접 적는다.",
    "pain_points": "같은 회의실과 시간에 두 팀이 예약하는 일이 생긴다.",
    "evidence": [
      "지난달 중복 예약 12건"
    ]
  },
  "goals": {
    "expected_change": "직원이 엑셀을 열지 않고 예약하며, 중복 예약이 사라진다.",
    "metrics": [
      {
        "name": "월 중복 예약 수",
        "current_value": "12건",
        "target_value": "0건",
        "measurement_method": "저장된 예약 기록에서 시간이 겹치는 예약을 센다.",
        "measurement_timing": "출시 1개월 뒤"
      }
    ]
  },
  "release_scope": {
    "features": [
      {
        "id": "FEAT-001",
        "name": "예약 현황 보기",
        "behavior_and_value": "날짜를 고르면 그날의 회의실별 예약 시간과 예약자 이름을 보여 준다.\n예약자 이름 아래에 회의 목적도 함께 보여 준다.",
        "priority": "높음",
        "included_in_release": true,
        "done_criteria": [
          "날짜를 고르면 그 날짜의 예약만 나타난다.",
          "예약이 없는 날짜를 고르면 \"예약이 없습니다\"라고 나타난다.",
          "예약 현황에서 예약자 이름 아래에 회의 목적이 표시된다."
        ]
      },
      {
        "id": "FEAT-002",
        "name": "회의실 예약",
        "behavior_and_value": "회의실, 날짜, 시작 시간, 끝 시간, 예약자 이름, 취소 비밀번호를 입력하면 예약을 저장한다.\n회의 목적을 선택 입력할 수 있다.",
        "priority": "높음",
        "included_in_release": true,
        "done_criteria": [
          "빈 시간에 예약하면 예약 현황에 나타난다.",
          "같은 회의실에 시간이 겹치는 예약이 있으면 저장되지 않는다.",
          "앞 예약이 끝나는 시간에 바로 시작하는 예약은 저장된다.",
          "회의 목적은 선택 입력이며 30자 이하로 입력할 수 있다."
        ]
      },
      {
        "id": "FEAT-003",
        "name": "예약 취소",
        "behavior_and_value": "예약할 때 정한 취소 비밀번호를 입력하면 예약을 취소한다.",
        "priority": "중간",
        "included_in_release": true,
        "done_criteria": [
          "비밀번호가 맞으면 예약이 예약 현황에서 사라진다.",
          "비밀번호가 틀리면 예약이 그대로 남는다."
        ]
      }
    ],
    "out_of_scope": [
      "로그인",
      "반복 예약",
      "외부 손님 예약"
    ],
    "supported_platforms": [
      "PC 웹 브라우저"
    ],
    "project_type": "웹 서비스",
    "tech_stack": [
      {
        "area": "백엔드",
        "choice": "Python, FastAPI",
        "reason": "팀이 익숙하고 빠르게 만들 수 있다.",
        "origin": "explicit"
      },
      {
        "area": "화면",
        "choice": "React",
        "reason": "예약 현황을 새로고침 없이 바꿔 보여 줄 수 있다.",
        "origin": "explicit"
      },
      {
        "area": "데이터베이스",
        "choice": "SQLite",
        "reason": "별도 서버 없이 쓸 수 있다.",
        "origin": "explicit"
      }
    ],
    "service_components_and_integrations": "웹 화면, API 서버, 데이터베이스로 구성하고 외부 연동은 없다.",
    "access_install_and_run": "설치 없이 사내망에서 웹 주소로 접속한다."
  },
  "user_experience": {
    "flow": "예약 현황에서 빈 시간을 확인하고, 예약 입력에서 예약한 뒤, 예약 현황으로 돌아온다. 취소는 예약 현황에서 한다.",
    "screens": [
      {
        "id": null,
        "screen_or_step": "예약 현황",
        "displayed_information": "고른 날짜의 회의실별 예약 시간, 예약자 이름\n, 예약자 이름 아래의 회의 목적",
        "input_fields": [
          "날짜",
          "취소 비밀번호"
        ],
        "user_action": "날짜 고르기, 예약하기 버튼 누르기, 취소 버튼 누르기",
        "next_screen": "예약 입력",
        "related_features": [
          "FEAT-001",
          "FEAT-003"
        ]
      },
      {
        "id": null,
        "screen_or_step": "예약 입력",
        "displayed_information": "회의실 목록, 입력 오류 안내",
        "input_fields": [
          "회의실",
          "날짜",
          "시작 시간",
          "끝 시간",
          "예약자 이름",
          "취소 비밀번호",
          "회의 목적"
        ],
        "user_action": "내용을 입력하고 예약 버튼 누르기",
        "next_screen": "예약 현황",
        "related_features": [
          "FEAT-002"
        ]
      }
    ],
    "design_links": []
  },
  "policies": {
    "eligibility_and_permissions": "사내망에 접속한 직원은 누구나 예약할 수 있고, 취소 비밀번호를 아는 사람만 취소할 수 있다.",
    "behavior_and_state_changes": "예약을 저장하면 '예약됨', 취소하면 '취소됨' 상태가 된다. 취소된 시간은 다시 예약할 수 있다.",
    "exceptions": [
      {
        "condition": "같은 회의실에 시간이 겹치는 예약이 있음",
        "system_response": "예약을 저장하지 않는다.",
        "user_guidance": "\"이미 예약된 시간입니다\"라고 보여 준다.",
        "recovery": "입력한 내용을 유지하고 다른 시간을 고르게 한다.",
        "related_features": [
          "FEAT-002"
        ]
      },
      {
        "condition": "취소 비밀번호가 틀림",
        "system_response": "예약을 취소하지 않는다.",
        "user_guidance": "\"비밀번호가 맞지 않습니다\"라고 보여 준다.",
        "recovery": "비밀번호를 다시 입력하게 한다.",
        "related_features": [
          "FEAT-003"
        ]
      }
    ],
    "open_considerations": [
      "관리자가 회의실 목록을 바꾸는 기능은 출시 후에 검토한다."
    ]
  },
  "data_rules": {
    "fields": [
      {
        "name": "회의실",
        "purpose": "예약할 장소 구분",
        "source": "사용자가 목록에서 선택",
        "format_and_structure": "A회의실, B회의실, C회의실 중 하나",
        "required": true,
        "related_features": [
          "FEAT-001",
          "FEAT-002"
        ]
      },
      {
        "name": "예약 시간",
        "purpose": "예약 현황 표시와 중복 확인",
        "source": "사용자 입력",
        "format_and_structure": "날짜, 시작 시간, 끝 시간",
        "required": true,
        "related_features": [
          "FEAT-001",
          "FEAT-002"
        ]
      },
      {
        "name": "예약자 이름",
        "purpose": "누가 예약했는지 표시",
        "source": "사용자 입력",
        "format_and_structure": "20자 이하 글자",
        "required": true,
        "related_features": [
          "FEAT-001",
          "FEAT-002"
        ]
      },
      {
        "name": "취소 비밀번호",
        "purpose": "취소할 수 있는 사람 확인",
        "source": "사용자 입력",
        "format_and_structure": "숫자 4자리",
        "required": true,
        "related_features": [
          "FEAT-002",
          "FEAT-003"
        ]
      },
      {
        "name": "회의 목적",
        "purpose": "예약 현황에서 예약자 이름 아래에 표시",
        "source": "사용자 입력",
        "format_and_structure": "30자 이하 글자",
        "required": false,
        "related_features": [
          "FEAT-001",
          "FEAT-002"
        ]
      }
    ],
    "storage_and_management": "예약은 데이터베이스에 저장하고, 취소한 예약도 기록으로 남긴다. 취소 비밀번호는 원래 값을 알 수 없게 해시로 저장한다.",
    "input_validation": "09:00부터 18:00까지 30분 단위로 예약할 수 있고, 끝 시간은 시작 시간보다 늦어야 한다.",
    "error_and_integrity_handling": "저장에 실패하면 예약을 남기지 않고, 입력한 내용을 유지한 채 다시 시도하게 한다."
  },
  "release_plan": {
    "milestones": [
      {
        "stage": "개발",
        "schedule": "2026-12-07 ~ 2026-12-11",
        "owner": "김하나",
        "deliverable": "회의실 예약 웹 서비스",
        "completion_criteria": "세 기능의 완료 기준을 모두 통과한다."
      },
      {
        "stage": "출시",
        "schedule": "2026-12-14",
        "owner": "이두리",
        "deliverable": "사내 접속 주소",
        "completion_criteria": "직원이 주소로 접속해 예약할 수 있다."
      }
    ],
    "pre_launch_checks": [
      "겹치는 시간의 예약이 막히는지, 틀린 비밀번호로 취소되지 않는지 확인한다."
    ],
    "post_launch_checks": [
      "1개월 뒤 월 중복 예약 수가 0건인지 확인한다."
    ],
    "glossary_and_references": [
      {
        "name": "중복 예약",
        "definition": "같은 회의실에 시간이 겹치는 예약이 둘 이상 있는 것",
        "url": null
      }
    ]
  }
}
```