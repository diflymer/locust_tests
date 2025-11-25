import grpc
import random
import time
from locust import User, task, between
from locust.exception import RescheduleTask
import glossary_pb2
import glossary_pb2_grpc

class GrpcGlossaryUser(User):
    """
    Пользователь для тестирования gRPC сервиса глоссария
    """
    wait_time = between(1, 3)  # Пауза между запросами 1-3 секунды

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.terms = []  # Кэшируем список терминов
        self.created_terms = []  # Отслеживаем созданные термины для очистки
        self.channel = None
        self.stub = None

    def on_start(self):
        """Выполняется при старте пользователя"""
        try:
            # Создаем gRPC канал и stub
            self.channel = grpc.insecure_channel('localhost:50051')
            self.stub = glossary_pb2_grpc.GlossaryServiceStub(self.channel)
            self.get_all_terms()  # Получаем начальный список терминов
        except Exception as e:
            print(f"Failed to connect to gRPC server: {e}")
            raise

    def on_stop(self):
        """Выполняется при остановке пользователя"""
        if self.channel:
            self.channel.close()

        # Очистка созданных данных
        if self.stub:
            for term_name in self.created_terms:
                try:
                    request = glossary_pb2.TermRequest(name=term_name)
                    self.stub.DeleteTerm(request)
                except:
                    pass  # Игнорируем ошибки при очистке

    def get_all_terms(self):
        """Получить все термины"""
        try:
            request = glossary_pb2.Empty()
            response = self.stub.GetAllTerms(request)
            self.terms = response.terms
        except Exception as e:
            print(f"Failed to get all terms: {e}")

    @task(4)  # 40% запросов - чтение всех терминов
    def read_all_terms(self):
        """Чтение всех терминов"""
        try:
            request = glossary_pb2.Empty()
            start_time = time.time()
            response = self.stub.GetAllTerms(request)
            response_time = (time.time() - start_time) * 1000  # в миллисекундах

            self.terms = response.terms
            self.environment.events.request.fire(
                request_type="grpc",
                name="GetAllTerms",
                response_time=response_time,
                response_length=len(response.terms),
                exception=None
            )
        except Exception as e:
            self.environment.events.request.fire(
                request_type="grpc",
                name="GetAllTerms",
                response_time=0,
                response_length=0,
                exception=e
            )

    @task(3)  # 30% запросов - чтение конкретного термина
    def read_single_term(self):
        """Чтение конкретного термина"""
        if not self.terms:
            self.get_all_terms()
            if not self.terms:
                return

        term = random.choice(self.terms)
        term_name = term.name

        try:
            request = glossary_pb2.TermRequest(name=term_name)
            start_time = time.time()
            response = self.stub.GetTerm(request)
            response_time = (time.time() - start_time) * 1000

            self.environment.events.request.fire(
                request_type="grpc",
                name="GetTerm",
                response_time=response_time,
                response_length=1,
                exception=None
            )
        except grpc.RpcError as e:
            self.environment.events.request.fire(
                request_type="grpc",
                name="GetTerm",
                response_time=0,
                response_length=0,
                exception=e
            )
        except Exception as e:
            self.environment.events.request.fire(
                request_type="grpc",
                name="GetTerm",
                response_time=0,
                response_length=0,
                exception=e
            )

    @task(2)  # 20% запросов - создание нового термина
    def create_term(self):
        """Создание нового термина"""
        term_number = random.randint(1000, 9999)
        term_name = f"TestTerm{term_number}"
        definition = f"Тестовое определение термина {term_number} для нагрузочного тестирования"

        try:
            request = glossary_pb2.TermCreateRequest(name=term_name, definition=definition)
            start_time = time.time()
            response = self.stub.CreateTerm(request)
            response_time = (time.time() - start_time) * 1000

            self.created_terms.append(term_name)
            self.environment.events.request.fire(
                request_type="grpc",
                name="CreateTerm",
                response_time=response_time,
                response_length=1,
                exception=None
            )
        except grpc.RpcError as e:
            if e.code() == grpc.StatusCode.ALREADY_EXISTS:
                # Термин уже существует - это нормально для нагрузочного тестирования
                self.environment.events.request.fire(
                    request_type="grpc",
                    name="CreateTerm",
                    response_time=0,
                    response_length=0,
                    exception=None  # Не считаем ошибкой
                )
            else:
                self.environment.events.request.fire(
                    request_type="grpc",
                    name="CreateTerm",
                    response_time=0,
                    response_length=0,
                    exception=e
                )
        except Exception as e:
            self.environment.events.request.fire(
                request_type="grpc",
                name="CreateTerm",
                response_time=0,
                response_length=0,
                exception=e
            )

    @task(1)  # 10% запросов - обновление термина
    def update_term(self):
        """Обновление существующего термина"""
        if not self.terms:
            self.get_all_terms()
            if not self.terms:
                return

        term = random.choice(self.terms)
        term_name = term.name
        new_definition = f"Обновленное определение {random.randint(1000, 9999)}"

        try:
            request = glossary_pb2.TermUpdateRequest(name=term_name, definition=new_definition)
            start_time = time.time()
            response = self.stub.UpdateTerm(request)
            response_time = (time.time() - start_time) * 1000

            self.environment.events.request.fire(
                request_type="grpc",
                name="UpdateTerm",
                response_time=response_time,
                response_length=1,
                exception=None
            )
        except grpc.RpcError as e:
            self.environment.events.request.fire(
                request_type="grpc",
                name="UpdateTerm",
                response_time=0,
                response_length=0,
                exception=e
            )
        except Exception as e:
            self.environment.events.request.fire(
                request_type="grpc",
                name="UpdateTerm",
                response_time=0,
                response_length=0,
                exception=e
            )
