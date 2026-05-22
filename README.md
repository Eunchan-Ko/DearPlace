# DearPlace(데이트 코스 추천 서비스)
## 프로젝트 소개
- 데이트 코스 추천 서비스

## 프로젝트 기간
- 2026.05.04 ~ 2026.06.23

## 프로젝트 경로
domain.com
/api # API application
    /places
        /create
        /get
    /accounts
/places # Places application
/accounts # Accounts application

## 프로젝트 구조
📁 **Project Structure**
<br>
📌 `.` <br>
├ 📂 [DearPlace](DearPlace) # Project<br>
│&nbsp; ├ 📄 settings.py <br>
├ 📂 [api](api) # API application<br>
│&nbsp; └ 📄 urls.py <br>
├ 📂 [places](places) # Places application<br>
│&nbsp; ├ 📄 models.py <br>
│&nbsp; ├ 📄 serializers.py <br>
│&nbsp; ├ 📄 urls.py <br>
│&nbsp; └ 📄 views.py <br>
├ 📂 [accounts](accounts) # Accounts application<br>
│&nbsp; ├ 📄 urls.py <br>
│&nbsp; └ 📄 views.py <br>