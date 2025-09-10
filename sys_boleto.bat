@echo off
cd C:\Users\xxxxxxxxxxxxx\Desktop\leitor_boleto

:: Ativa o ambiente virtual
call .\env\Scripts\activate

:: Roda o Streamlit usando o caminho completo
call .\env\Scripts\streamlit.exe run boleto.py

:: Desativa o ambiente virtual (opcional)
call deactivate
pause
