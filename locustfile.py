import json
import random
import time
from locust import HttpUser, task, between
from locust.exception import RescheduleTask

class GlossaryUser(HttpUser):
    """
    Пользователь для тестирования REST API глоссария на FastAPI
    """
    wait_time = between(1, 3)  # Пауза между запросами 1-3 секунды

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.terms = []  # Кэшируем список терминов
        self.created_terms = []  # Отслеживаем созданные термины для очистки

    def on_start(self):
        """Выполняется при старте пользователя"""
        self.get_all_terms()  # Получаем начальный список терминов

    def get_all_terms(self):
        """Получить все термины"""
        with self.client.get("/terms", catch_response=True) as response:
            if response.status_code == 200:
                self.terms = response.json()
            else:
                response.failure(f"Failed to get all terms: {response.status_code}")

    @task(4)  # 40% запросов - чтение всех терминов
    def read_all_terms(self):
        """Чтение всех терминов"""
        with self.client.get("/terms", catch_response=True) as response:
            if response.status_code == 200:
                self.terms = response.json()
            else:
                response.failure(f"Failed to read all terms: {response.status_code}")

    @task(3)  # 30% запросов - чтение конкретного термина
    def read_single_term(self):
        """Чтение конкретного термина"""
        if not self.terms:
            self.get_all_terms()
            if not self.terms:
                return

        term = random.choice(self.terms)
        term_name = term['name']

        with self.client.get(f"/terms/{term_name}", catch_response=True) as response:
            if response.status_code == 200:
                pass  # Успешный запрос
            elif response.status_code == 404:
                response.failure("Term not found")
            else:
                response.failure(f"Failed to read term: {response.status_code}")

    @task(2)  # 20% запросов - создание нового термина
    def create_term(self):
        """Создание нового термина"""
        term_number = random.randint(1000, 9999)
        new_term = {
            "name": f"TestTerm{term_number}",
            "definition": f"Тестовое определение термина {term_number} для нагрузочного тестирования"
        }

        with self.client.post("/terms", json=new_term, catch_response=True) as response:
            if response.status_code == 200:
                self.created_terms.append(new_term['name'])
            elif response.status_code == 400:
                # Термин уже существует - это нормально для нагрузочного тестирования
                pass
            else:
                response.failure(f"Failed to create term: {response.status_code}")

    @task(1)  # 10% запросов - обновление термина
    def update_term(self):
        """Обновление существующего термина"""
        if not self.terms:
            self.get_all_terms()
            if not self.terms:
                return

        term = random.choice(self.terms)
        term_name = term['name']

        update_data = {
            "definition": f"Обновленное определение {random.randint(1000, 9999)}"
        }

        with self.client.put(f"/terms/{term_name}", json=update_data, catch_response=True) as response:
            if response.status_code == 200:
                pass
            elif response.status_code == 404:
                response.failure("Term not found")
            else:
                response.failure(f"Failed to update term: {response.status_code}")

    def on_stop(self):
        """Выполняется при остановке пользователя - очистка созданных данных"""
        for term_name in self.created_terms:
            try:
                self.client.delete(f"/terms/{term_name}")
            except:
                pass  # Игнорируем ошибки при очистке
