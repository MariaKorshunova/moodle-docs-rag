# MoodleDocs 4.5 · Вопросы для проверки поиска

**40 сценариев** для ассистента преподавателя:
-  Для Q001–Q028 достаточно одного фрагмента,
- для Q029–Q040 нужны два разных документа. 

В каждом блоке приведены эталонный ответ, ссылка на редакцию статьи, название раздела и строки HTML в сохранённом корпусе.  Альтернативный фрагмент подтверждает ту же часть ответа, можно засчитать любой из двух.

[Перейти к составным вопросам](#multi) · [Перейти к одиночным вопросам](#single)

<a id="single"></a>

## Вопросы с одним подтверждением

### Q001 · Настройки и прохождение теста

Поиск правила · `test`

**Готовлю памятку к пробному тесту. Если оставить стандартные настройки, можно ли вернуться к предыдущему вопросу и когда появятся баллы и комментарии?**

I’m writing instructions for a practice quiz. With the default settings, can students go back to earlier questions, and when will they see their scores and feedback?

**Эталонный ответ.** Да, между вопросами можно свободно переходить. Баллы и обратная связь появятся после завершения теста.

[D01 · Quiz activity](https://docs.moodle.org/405/en/index.php?title=Quiz_activity&oldid=150769#How_is_it_set_up%3F) · How is it set up? · HTML · строка 350

> With the default settings, students can repeat the quiz, moving freely between questions, each on a different page. There is no time limit and scores and feedback display once they have completed the quiz.  

---

### Q002 · Настройки и прохождение теста

Диагностика · `dev`

**У теста нет даты закрытия. Я разрешила показывать правильные ответы только после закрытия. Студент сдал тест вчера. Почему он до сих пор не видит правильные ответы?**

The quiz has no closing date. I set the correct answers to appear only after it closes. A student submitted yesterday. Why is the answer key still hidden?

**Эталонный ответ.** Без даты закрытия период «After the quiz is closed» не наступит. Через две минуты после сдачи начинается период «Later, while the quiz is still open», и он не заканчивается.

[D02 · Quiz settings](https://docs.moodle.org/405/en/index.php?title=Quiz_settings&oldid=150768#Review_options) · Review options · HTML · строки 451–454

> Later, while the quiz is still open  
> means after 2 minutes, but before the close date (if the quiz does not have a close date, this phase never ends).  
> After the quiz is closed  
> means what it says (you never get here for quizzes without a close date).  

---

### Q003 · Настройки и прохождение теста

Настройка · `test`

**В первой части контрольной вопросы можно перемешивать, а во второй каждый шаг опирается на предыдущий. Как сохранить порядок только во второй части?**

I can randomise the first part of the exam, but the second is a sequence of dependent steps. How do I keep just the second part in order?

**Эталонный ответ.** Разделите вопросы на две секции. Включите Shuffle только в первой секции, во второй оставьте флажок снятым.

[D03 · Building Quiz](https://docs.moodle.org/405/en/index.php?title=Building_Quiz&oldid=149302#Randomising_the_order_questions_appear) · Quiz layout › Randomising the order questions appear · HTML · строка 452

> Where questions are in different sections (see Section headings above), each section has its own 'Shuffle' box to tick. This means that you can mix up questions in one section, but in another section, where their order is important, you can keep them in the order you need them to display:  

---

### Q004 · Настройки и прохождение теста

Поиск правила · `dev`

**Студент пишет тест с включённым автосохранением. Что он увидит, если Moodle обнаружит обрыв связи, и что ему предложат сделать?**

A student is taking a quiz with autosave enabled. If Moodle detects a lost internet connection, what will the student see and what will they be asked to do?

**Эталонный ответ.** Появится предупреждение с предложением записать последние ответы.

[D04 · Using Quiz](https://docs.moodle.org/405/en/index.php?title=Using_Quiz&oldid=149739#Autosave) · How students take a quiz › Autosave · HTML · строка 355

> If Moodle detects that the student's Internet connection has dropped, and the Quiz autosave feature is enabled, a warning message is displayed, prompting the student to make a note of recent responses.  

---

### Q005 · Настройки и прохождение теста

Диагностика · `test`

**После ручной правки оценки прямо в журнале более удачная пересдача её не меняет. Как вернуть обновление оценки из теста?**

I typed a grade directly into the gradebook. A better quiz retake no longer updates it. How can I restore updates from the quiz?

**Эталонный ответ.** При ручном вводе установился флажок Overridden. Включите редактирование в отчёте по оценкам, откройте нужную оценку, снимите этот флажок и сохраните изменения.

[D05 · Quiz FAQ](https://docs.moodle.org/405/en/index.php?title=Quiz_FAQ&oldid=150408#I%27ve_entered_quiz_grades_manually_in_the_gradebook._How_can_I_allow_students_to_improve_on_these_grades%3F) · Grades › I've entered quiz grades manually in the gradebook. How can I allow students to improve on these grades? · HTML · строки 658–659

> When a grade is entered directly in the gradebook, an "overridden" flag is set, meaning that the grade can no longer be changed from within the quiz.  
> However, the flag can be removed by turning editing on in the grader report, then clicking the edit grade icon, unchecking the overridden box and saving the changes.  

---

### Q006 · Настройки и прохождение теста

Ограничение · `test`

**Можно ли штатными настройками заблокировать сдачу теста, пока студент не заполнит все ответы без исключения?**

Can I use the built-in quiz settings to block final submission as long as even one question is unanswered?

**Эталонный ответ.** Нет. Штатной настройки, которая требует ответить на каждый вопрос перед сдачей, нет.

[D05 · Quiz FAQ](https://docs.moodle.org/405/en/index.php?title=Quiz_FAQ&oldid=150408#How_can_I_force_my_students_to_answer_all_the_question_in_a_quiz_before_they_submit%3F) · Attempts › How can I force my students to answer all the question in a quiz before they submit? · HTML · строки 573–576

> How can I force my students to answer all the question in a quiz before they submit?  
> There are various ways to answer this:  
> You can't.  

---

### Q007 · Банк вопросов и права

Диагностика · `test`

**Удалила из банка вопрос, который всё ещё используется в тесте. Осталась ли запись в базе и как снова найти её в списке?**

I deleted a bank question that a quiz still uses. Is the database record gone, and how can I find it in the list again?

**Эталонный ответ.** Вопрос остаётся в базе как скрытый. Включите «Also show old questions».

[D06 · Question bank](https://docs.moodle.org/405/en/index.php?title=Question_bank&oldid=150556#Select_a_category) · Select a category · HTML · строка 365

> If a question is deleted when it is still being used by a quiz, then it is not removed from the database, because that would cause all sorts of problems. Instead it is just set to hidden. 'Also show old questions' is for showing these hidden questions.  

---

### Q008 · Банк вопросов и права

Ограничение · `test`

**Хочу удалить категорию вместе с её содержимым. Что произойдёт с вопросами и изменится ли ответ, если это последняя категория в данном контексте?**

I want to delete a category along with its contents. What happens to the questions, and what if this is the last category in its context?

**Эталонный ответ.** Для непустой категории нужно выбрать другую категорию, куда перейдут вопросы. Последнюю категорию контекста нельзя удалить или переместить.

[D07 · Question categories](https://docs.moodle.org/405/en/index.php?title=Question_categories&oldid=149650#Deleting_Categories) · Category Set Up and Management › Deleting Categories · HTML · строка 357

> However, if you try to delete a category containing questions, then you will be asked to specify another category to move them to. You cannot delete or move the last category in any context, there must always be one category in a context.  

---

### Q009 · Банк вопросов и права

Диагностика · `test`

**От имени преподавателя не видно ни одной категории вопросов в нужном контексте. Какое условие в правах доступа может скрыть их все?**

A teacher cannot see any question categories in a particular context. What permission condition would hide all of them?

**Эталонный ответ.** Категории скрыты, если в этом контексте у преподавателя нет прав ни на одно действие.

[D08 · Question contexts](https://docs.moodle.org/405/en/index.php?title=Question_contexts&oldid=143607) · Introduction · HTML · строка 357

> If you don't have permission to do anything in a context, then the categories in that context will not be visible to you.  

---

### Q010 · Банк вопросов и права

Поиск правила · `test`

**У роли есть право moodle/question:editall, но нет moodle/question:editmine. Придётся ли отдельно разрешать редактирование собственных вопросов в том же контексте?**

A role has moodle/question:editall but lacks moodle/question:editmine. Does the user need a separate grant to edit their own questions in that context?

**Эталонный ответ.** Нет. Право с суффиксом all распространяется на все вопросы, включая собственные. При его наличии Moodle не проверяет mine.

[D09 · Question permissions](https://docs.moodle.org/405/en/index.php?title=Question_permissions&oldid=139724#Technical_notes_for_administrators) · Technical notes for administrators · HTML · строка 352

> all means all questions, and if you have the all capability, mine is not tested.  

---

### Q011 · Импорт и экспорт

Настройка · `test`

**При импорте встретился нестандартный процент за вариант ответа. Какое значение Match grades отклонит вопрос с ошибкой, а какое заменит процент ближайшим допустимым?**

An imported answer has a nonstandard percentage. Which Match grades option rejects the question with an error, and which one substitutes the closest allowed value?

**Эталонный ответ.** Error if grade not listed выдаст ошибку и пропустит этот вопрос. Nearest grade if not listed заменит процент ближайшим допустимым.

[D10 · Import questions](https://docs.moodle.org/405/en/index.php?title=Import_questions&oldid=146503#Match_grades) · Match grades · HTML · строки 480–481

> Error if grade not listed - If a question contains any grades not found in the list an error is displayed and that question will not be imported.  
> Nearest grade if not listed - If a grade is found that does not match a value in the list, the grade is changed to the closest matching value in the list  

---

### Q012 · Импорт и экспорт

Порядок действий · `dev`

**В редакторе теста хочу скачать в XML только один вопрос из большой категории. Где найти команду выгрузки именно этого вопроса?**

I’m editing a quiz and need an XML file for just one question from a large category. Where is the download command for that item?

**Эталонный ответ.** Откройте Preview question у нужного вопроса и нажмите «Download this question in Moodle XML format».

[D11 · Export questions](https://docs.moodle.org/405/en/index.php?title=Export_questions&oldid=147391#How_to_export_a_single_question_in_XML_format) · How to export a single question in XML format · HTML · строки 346–351

> Click on the "Preview question" icon of the file you want to export:  
> Click on the "Download this question in Moodle XML format":  

---

### Q013 · Импорт и экспорт

Поиск правила · `test`

**Пишу вопрос в GIFT. Какими маркерами отделить комментарий к конкретному варианту ответа и общее пояснение ко всему вопросу?**

I’m writing a GIFT item. Which markers distinguish feedback on a particular answer choice from general feedback for the whole question?

**Эталонный ответ.** После варианта поставьте один символ &#35; перед комментарием. Общее пояснение начинайте с четырёх символов &#35;&#35;&#35;&#35;.

[D12 · GIFT format](https://docs.moodle.org/405/en/index.php?title=GIFT_format&oldid=144310#Format_symbols) · General instructions › Format symbols · HTML · строки 408–413

> &#35;feedback text  
> Answer feedback for preceding multiple, fill-in-the-blank, or numeric answers  
> &#35;&#35;&#35;&#35;general feedback  
> General feedback  

---

### Q014 · Импорт и экспорт

Диагностика · `test`

**Генератор Moodle XML оставляет пустую строку перед декларацией и ставит открывающий тег quiz сразу после неё на той же строке. Как исправить начало файла для импорта?**

My Moodle XML generator leaves a blank line before the declaration and puts the opening quiz tag on the same line as the declaration. How should the file start for import?

**Эталонный ответ.** Уберите начальную пустую строку. На первой строке оставьте только XML-декларацию, а тег &lt;quiz&gt; перенесите на следующую.

[D13 · Moodle XML format](https://docs.moodle.org/405/en/index.php?title=Moodle_XML_format&oldid=148071#Overall_structure_of_XML_file) · Overall structure of XML file · HTML · строка 348

> It is important to make sure the xml tag only is really the first line of the file. A blank first line, or additional tags on the first line will confuse the Moodle XML parser.  

---

### Q015 · Типы вопросов

Настройка · `test`

**Студенты должны перетащить метки на карту. Какой тип вопроса выбрать, чтобы заранее не показывать границы правильных зон?**

Students need to place markers on a map. Which question type keeps the target areas invisible to them?

**Эталонный ответ.** Выберите Drag and drop markers. Студенту не показываются заранее заданные области на фоновом изображении.

[D14 · Question types](https://docs.moodle.org/405/en/index.php?title=Question_types&oldid=149313#Drag_and_drop_markers) · Standard question types › Drag and drop markers · HTML · строки 379–380

> Drag and drop markers  
> Students drop markers onto a selected area on a background image.Unlike the Drag and drop onto image question type, there are no predefined areas on the underlying image that are visible to the student.  

---

### Q016 · Поведение вопросов

Интерпретация · `dev`

**Студент оспаривает результат в режиме CBM. Почему за неверный ответ при максимальной уверенности он получил −2 вместо нуля?**

A student disputes their CBM score. Why did a wrong answer at the highest confidence level earn −2 instead of zero?

**Эталонный ответ.** При оценивании с учётом уверенности балл зависит и от ответа, и от заявленной уверенности. В примере для неверного ответа с уровнем very sure балл снижается с 0 до −2.

[D15 · Question behaviours](https://docs.moodle.org/405/en/index.php?title=Question_behaviours&oldid=149741#Certainty-based_marking) · Certainty-based marking · HTML · строки 357–358

> Certainty-based marking  
> When a student answers a question they also have to state how sure they are of the answer: not very (less than 67%); fairly (more than 67%) or very (more than 80%). Their grading is then adjusted according to how certain they are, which means that for example if they answered correctly but were only guessing, their mark is adjusted from 1 to 0.33. If they answered wrongly but were very sure, their mark is adjusted from 0 to -2.  

---

### Q017 · Типы вопросов

Расчёт · `test`

**В вопросе с несколькими верными вариантами студент отметил ответы с весами +50%, −50% и −50%. Какой процент от максимума он получит за этот вопрос?**

A student ticked three boxes in a multiple-answer question worth +50%, −50% and −50% respectively. What percentage of the available mark will they get for this item?

**Эталонный ответ.** 0%. Сумма весов равна −50%, а отрицательный итог за вопрос с несколькими ответами Moodle заменяет нулём.

[D16 · Multiple Choice question type](https://docs.moodle.org/405/en/index.php?title=Multiple_Choice_question_type&oldid=148694#Multiple-answer_questions) · Multiple-answer questions · HTML · строка 357

> Each answer may carry a positive or negative grade, so that choosing ALL the options will not necessarily result in good grade. If the total grade is negative then the total grade for this question will be zero.  

---

### Q018 · Типы вопросов

Диагностика · `test`

**Переношу числовой ответ из GIFT в пропуск Cloze. Диапазон 48..52 не принимается. Как записать тот же диапазон через значение и допуск?**

I’m moving a numeric answer from GIFT to a Cloze blank. The range 48..52 fails. How do I express the same range as a value and tolerance?

**Эталонный ответ.** Укажите 50:2. Центр интервала равен 50, допустимое отклонение равно 2. Синтаксис с двумя точками в числовом поле Cloze не работает.

[D17 · Embedded Answers (Cloze) question type](https://docs.moodle.org/405/en/index.php?title=Embedded_Answers_%28Cloze%29_question_type&oldid=150683#Syntax_for_numerical_Cloze_questions) · Numerical Cloze questions › Syntax for numerical Cloze questions · HTML · строка 624

> =23.8:0.1 = or %100% means correct if the answer is 23.8 with an accepted error of 0.1, then any number between 23.7 and 23.9 will be accepted as correct. (In the GIFT numerical question one can express an interval like this 13..15 or 14:1 but in Cloze only 14:1 works.)  

---

### Q019 · Типы вопросов

Расчёт · `test`

**В задаче по физике правильный ответ равен 7300 Вт с допуском 200 Вт. Какой множитель задать для кВт и какой допуск получится в этих единицах?**

A physics question accepts 7300 W with a tolerance of 200 W. What multiplier should I set for kW, and what tolerance will apply in that unit?

**Эталонный ответ.** Задайте множитель 0,001. Он применяется и к допуску, поэтому получится 7,3 кВт ± 0,2 кВт.

[D18 · Numerical question type](https://docs.moodle.org/405/en/index.php?title=Numerical_question_type&oldid=142540#Numerical_question_set-up) · Numerical question set-up · HTML · строка 374

> So, if your main answer was 5500 with unit W, you can also add the unit kW with a multiplier of 0.001. This means that the answers '5500', '5500W' or '5.5kW' would all be marked correct. Note that the accepted error is also multiplied, so an allowed error of 100W would become an error of 0.1kW.  

Допустимая альтернатива · [D20 · Calculated question type](https://docs.moodle.org/405/en/index.php?title=Calculated_question_type&oldid=144718#Page_1._Editing_a_Calculated_question) · Question set-up › Page 1. Editing a Calculated question · HTML · строка 405

> So, if your main answer was 5500 with unit W, you can also add the unit kW with a multiplier of 0.001. This means that the answers '5500', '5500W' or '5.5kW' would all be marked correct. Note that the accepted error is also multiplied, so an allowed error of 100W would become an error of 0.1kW.  

---

### Q020 · Типы вопросов

Настройка · `test`

**В обычном вопросе «Краткий ответ» хочу поставить поле ввода прямо в середину фразы. Сколько символов подчёркивания нужно оставить в месте пропуска?**

For a standard Short Answer question, I want the input box in the middle of a sentence. How many underscores do I need at the gap?

**Эталонный ответ.** Поставьте подряд не менее пяти символов подчёркивания в нужном месте текста.

[D19 · Short-Answer question type](https://docs.moodle.org/405/en/index.php?title=Short-Answer_question_type&oldid=143597#Question_set-up) · Question set-up · HTML · строка 350

> Tip: Normally the answer box appears below the question text. However, if you include five or more underscores in the text, the input box will be placed there.  

---

### Q021 · Типы вопросов

Расчёт · `dev`

**В вычисляемом вопросе результат формулы равен 200. Почему при допуске 0,5 система принимает 250 в режиме Relative, а в режиме Nominal отклоняет?**

A calculated question evaluates to 200. With tolerance set to 0.5, why is 250 accepted under Relative but rejected under Nominal?

**Эталонный ответ.** Relative даёт отклонение 200 × 0,5 = 100 и диапазон от 100 до 300. Nominal допускает отклонение 0,5 и диапазон от 199,5 до 200,5. Число 250 входит только в первый диапазон.

[D20 · Calculated question type](https://docs.moodle.org/405/en/index.php?title=Calculated_question_type&oldid=144718#Tolerance) · Question set-up › Tolerance · HTML · строки 412–414

> Relative: A tolerance interval is calculated by multiplying the correct answer with 0.5, i.e. in this case we get 100 so for this tolerance the correct response must be between 100 and 300. (200 ± 100) This is useful if the magnitude of the correct answer can differ greatly between different wildcard values.  
> Nominal: This is the simplest tolerance type but not very powerful. The correct response must be between 199.5 and 200.5 (200 ± 0.5)  

Допустимая альтернатива · [D20 · Calculated question type](https://docs.moodle.org/405/en/index.php?title=Calculated_question_type&oldid=144718#Page_1._Editing_a_Calculated_question) · Question set-up › Page 1. Editing a Calculated question · HTML · строки 398–400

> So, if tolerance = t, correct answer = x and the difference between the user's answer and the correct answer is dx, then the tolerance types are as follows:  
> Nominal - mark correct if &#124;dx&#124; &lt;= t  
> Relative - mark correct if &#124;dx&#124; / x &lt;= t  

---

### Q022 · Типы вопросов

Настройка · `test`

**В вопросе «Эссе» студенты должны записывать устный ответ прямо в редакторе. Какой формат ответа включает кнопки записи звука и видео?**

Students need to record an oral response directly in the editor for an Essay question. Which response format provides the audio and video recording buttons?

**Эталонный ответ.** В поле Response format выберите «HTML editor with file picker».

[D21 · Essay question type](https://docs.moodle.org/405/en/index.php?title=Essay_question_type&oldid=148708#Response_options) · Creating an essay question › Response options · HTML · строка 357

> You should select 'HTML editor with file picker' if you wish to provide the audio and video recording buttons in the HTML editor.  

---

### Q023 · Отчёты и оценки

Порядок действий · `test`

**Мне нужно вручную исправить балл за вопрос, который система уже проверила автоматически. Как вывести такие вопросы в отчёте ручной проверки?**

I need to adjust a mark that Moodle awarded automatically. How can I include those questions in the manual grading report?

**Эталонный ответ.** На первом экране отчёта Manual grading включите опцию показа автоматически оценённых вопросов.

[D22 · Quiz reports](https://docs.moodle.org/405/en/index.php?title=Quiz_reports&oldid=124945#Manual_grading_report) · Manual grading report · HTML · строка 365

> The first screen of the report lists all the questions in the quiz that need to be, or have been, manually graded (for example essay questions) with the number of attempts. There is an option to also show the questions that have been automatically graded, which if useful if you ever need to edit the grades by hand.  

Допустимая альтернатива · [D26 · Quiz manual grading report](https://docs.moodle.org/405/en/index.php?title=Quiz_manual_grading_report&oldid=140642) · Introduction · HTML · строка 308

> The first screen of the report lists all the questions in the quiz that need to be, or have been, manually graded (for example essay questions) with the number of attempts. There is an option to also show the questions that have been automatically graded, which if useful if you ever need to edit the grades by hand.  

---

### Q024 · Отчёты и оценки

Интерпретация · `test`

**К тесту привязана версия 2 вопроса, в банке уже есть версия 3. Какую версию Moodle использует при перерасчёте сейчас и какую при выборе Always latest?**

My quiz is pinned to question version 2, but the bank now has version 3. Which version will regrading use with this setting and with Always latest?

**Эталонный ответ.** При фиксированной версии перерасчёт использует версию 2. С Always latest он возьмёт последнюю версию, в данном случае 3.

[D23 · Quiz grades report](https://docs.moodle.org/405/en/index.php?title=Quiz_grades_report&oldid=150555#Regrading_attempts) · Grades report › Regrading attempts · HTML · строка 338

> The version of the question used for regrading depends on the quiz configuration. For questions set to "Always latest" in the Questions page, regrading will use the most recent version of the question. However, if a specific question version is selected in the Questions page, that version will be used for regrading.  

---

### Q025 · Отчёты и оценки

Поиск правила · `dev`

**У студентов в одной позиции теста были разные случайные задания. Что можно вывести рядом с их ответами в отчёте Responses, чтобы понять, на что отвечал каждый и какой был ключ?**

Students got different random items in the same quiz slot. In the Responses report, what can I display alongside their answers to check what each student saw and what the key was?

**Эталонный ответ.** Можно вывести текст доставшегося студенту вопроса и правильный ответ для сравнения с его ответом.

[D24 · Quiz responses report](https://docs.moodle.org/405/en/index.php?title=Quiz_responses_report&oldid=117168) · Introduction · HTML · строка 333

> It is also possible to show the question text or the right answer, to compare with the student's response. This is helpful when the question is randomised.  

Допустимая альтернатива · [D22 · Quiz reports](https://docs.moodle.org/405/en/index.php?title=Quiz_reports&oldid=124945#Responses_report) · Responses report · HTML · строка 349

> It is also possible to show the question text or the right answer, to compare with the student's response. This is helpful when the question is randomised.  

---

### Q026 · Отчёты и оценки

Интерпретация · `test`

**Проверяю, равноценны ли варианты случайного задания на экзамене. Какие строки и какой показатель в статистике сравнить и что должно насторожить?**

I’m checking whether the random variants of an exam item are equally difficult. Which rows and statistic should I compare, and what would be a warning sign?

**Эталонный ответ.** Сравните Facility index в подстроках вариантов одной позиции. Большая разница может указывать на разную сложность вариантов.

[D25 · Quiz statistics report](https://docs.moodle.org/405/en/index.php?title=Quiz_statistics_report&oldid=150138#Ensuring_that_random_variants_are_fair) · Reasons to look at the statistics report › Ensuring that random variants are fair · HTML · строка 350

> To investigate the question variants examine the subsidiary rows that show all the different questions that appear in one particular place in the quiz. Look in particular at the 'Facility index', which indicates the percentage of your students who got that specific question right. If those numbers are very different for different variants, that is a sign the variants may not be of equal difficulty, therefore leading to an unfair assessment.  

---

### Q027 · Отчёты и оценки

Диагностика · `test`

**Первые попытки прошли при ошибочно выбранной ручной проверке всего теста. Теперь включена отложенная обратная связь. Станут ли старые попытки оцениваться автоматически?**

The first attempts were submitted while the whole quiz was accidentally set to Manual grading. I’ve switched to Deferred feedback. Will the old attempts now be marked automatically?

**Эталонный ответ.** Нет. Изменение режима не действует задним числом. Уже выполненные попытки придётся проверить вручную.

[D26 · Quiz manual grading report](https://docs.moodle.org/405/en/index.php?title=Quiz_manual_grading_report&oldid=140642#Manual_Grading_change_after_quiz_attempt) · Manual Grading change after quiz attempt · HTML · строка 331

> Example: setting a quiz to Manual grading and then changing it to Deferred feedback after attempting the quiz (or having previous attempts), will not activate automatic regrading for those attempts. I.e. those attempts will still need to be manually graded.  

Допустимая альтернатива · [D23 · Quiz grades report](https://docs.moodle.org/405/en/index.php?title=Quiz_grades_report&oldid=150555#Regrading_attempts) · Grades report › Regrading attempts · HTML · строка 342

> If you have accidentally set Question behaviour to "Manual grading", this means all questions, even usually automatically graded questions will not be automatically graded. Changing this setting to something like Deferred feedback, and then clicking Regrade will NOT change the state of the ungraded Multi-choice questions etc.  

---

### Q028 · Настройки и прохождение теста

Интерпретация · `test`

**Студент входит в две группы с лимитами 45 и 60 минут на один тест. Сколько времени он получит без личного исключения и сколько, если ему лично назначить 50 минут?**

A student belongs to two groups with time limits of 45 and 60 minutes for the same quiz. How long do they get without a user override, and what if I set a personal limit of 50 minutes?

**Эталонный ответ.** Без личного исключения действует наибольший групповой лимит, 60 минут. Индивидуальный лимит имеет приоритет, поэтому после его установки будет 50 минут.

[D02 · Quiz settings](https://docs.moodle.org/405/en/index.php?title=Quiz_settings&oldid=150768#Example_of_how_timing_is_handled) · Timing › Example of how timing is handled · HTML · строка 386

> If there is any user-specific override, then that is used, and the group overrides for that setting are not used at all. Otherwise, if there are multiple group overrides, the most generous values are used (the earliest open date, the latest close date, the longest time limit, the most number of attempts, and the student can type any of the passwords).  

---

<a id="multi"></a>

## Вопросы по двум документам

### Q029 · Настройки и прохождение теста

Расчёт · `test`

**В категории восемь вопросов. Два ещё в статусе Draft, остальные готовы. Один из готовых я уже добавила в тест как обязательный. Сколько дополнительных случайных вопросов максимум можно взять из этой же категории и почему?**

A category has eight questions. Two are still Draft and the rest are Ready. I already put one of the Ready questions in the quiz as a fixed item. How many more random questions can I draw from this category, and why?

**Эталонный ответ.** Максимум пять. Из восьми вопросов исключаем два черновика и один уже добавленный вопрос. При случайном выборе Moodle не повторяет ни его, ни другие вопросы в той же попытке.

**Часть 1.** Два черновика недоступны для случайного выбора.

[D05 · Quiz FAQ](https://docs.moodle.org/405/en/index.php?title=Quiz_FAQ&oldid=150408#I%27m_getting_the_error_%27_There_are_not_enough_questions_in_the_category..._%27_when_trying_to_add_random_questions_but_I_DO_definitely_have_enough_questions%21) · Errors › I'm getting the error ' There are not enough questions in the category... ' when trying to add random questions but I DO definitely have enough questions! · HTML · строка 740

> Check to see if you have any questions marked as 'Draft' rather than 'Ready'. They will not be available when you want to add random questions until you set them as 'Ready'.  

**Часть 2.** Вопросы в случайной выборке не повторяют друг друга и заранее добавленный вопрос.

[D03 · Building Quiz](https://docs.moodle.org/405/en/index.php?title=Building_Quiz&oldid=149302#Adding_a_random_question) · Adding questions › Adding a random question · HTML · строка 410

> The same question will never appear twice in a quiz. If you include several random questions, different questions will always be chosen for each. If you mix random questions with non-random questions, then the random questions will be selected so that they do not duplicate one of the non-random questions.  

---

### Q030 · Банк вопросов и права

Порядок действий · `test`

**Дублирую тест в том же курсе для второго потока. Хочу потом менять вопросы в копии независимо. Где хранить оригиналы до копирования и как открыть эту область банка вопросов?**

I’m duplicating a quiz within the same course for another cohort. I want to edit the copied questions independently. Where should I store the originals before duplicating, and how do I reach that context in the bank?

**Эталонный ответ.** Поместите вопросы в категорию самого исходного теста. Тогда при дублировании скопируются категория и вопросы. Откройте банк через исходный тест и выберите верхний контекст с его названием.

**Часть 1.** При дублировании вопросы копируются вместе с собственной категорией теста.

[D05 · Quiz FAQ](https://docs.moodle.org/405/en/index.php?title=Quiz_FAQ&oldid=150408#Copying_a_quiz) · General › Copying a quiz · HTML · строка 481

> If the questions are placed in a question category of the quiz, for example the "Default category for questions shared in the quiz context", the quiz is copied as well as the question category together with the questions it contains.  

**Часть 2.** Контекст конкретного теста доступен при входе в банк через этот тест и указан первым.

[D08 · Question contexts](https://docs.moodle.org/405/en/index.php?title=Question_contexts&oldid=143607#How_to_access_the_Quiz_activity_context) · How to access the Quiz activity context · HTML · строка 361

> You can only access the Quiz activity context of a quiz by going via the quiz to the question bank. The first context, at the top of the page, titled "Question categories for 'Quiz: name of the quiz', is the Quiz activity context.  

---

### Q031 · Банк вопросов и права

Настройка · `dev`

**Все курсы кафедры находятся в одной категории курсов. Какой самый узкий общий контекст подходит для их банка вопросов и какое право в нём проверить, если автор не может импортировать вопросы?**

All courses in a department sit in one course category. What is the narrowest shared context for their questions, and which capability should I check there if an author cannot import items?

**Эталонный ответ.** Используйте контекст общей категории курсов кафедры. Для импорта проверьте право moodle/question:add в этом контексте.

**Часть 1.** Контекст категории курсов охватывает все курсы внутри неё.

[D08 · Question contexts](https://docs.moodle.org/405/en/index.php?title=Question_contexts&oldid=143607) · Introduction · HTML · строка 355

> Course category contexts : questions available to all activity modules and courses in the course category (remember one course category can contain other course categories, you can share your questions in any parent course category).  

**Часть 2.** Право на импорт определяется moodle/question:add.

[D09 · Question permissions](https://docs.moodle.org/405/en/index.php?title=Question_permissions&oldid=139724#Technical_notes_for_administrators) · Technical notes for administrators · HTML · строка 339

> moodle/question:add - determines whether a user has permission to import questions  

---

### Q032 · Импорт и экспорт

Порядок действий · `test`

**Переношу банк с иллюстрациями через штатный экспорт и затем вручную правлю HTML в файле. Какой формат выбрать для сохранения картинок и во что заключить встроенную HTML-разметку перед импортом?**

I’m moving an illustrated question bank using built-in export and will edit the embedded HTML by hand. Which export format keeps the images, and how should I wrap HTML fragments before reimporting?

**Эталонный ответ.** Выберите Moodle XML. Поместите встроенные фрагменты HTML в секции CDATA, например &lt;![CDATA[&lt;p&gt;Текст&lt;/p&gt;]]&gt;.

**Часть 1.** Для экспорта вопросов с изображениями нужен Moodle XML.

[D11 · Export questions](https://docs.moodle.org/405/en/index.php?title=Export_questions&oldid=147391) · Introduction · HTML · строка 314

> Note: Images are only included if you export the questions using Moodle XML format.  

**Часть 2.** Встроенную HTML-разметку в XML следует поместить в CDATA.

[D13 · Moodle XML format](https://docs.moodle.org/405/en/index.php?title=Moodle_XML_format&oldid=148071#A_word_about_validity_%28and_CDATA%29) · A word about validity (and CDATA) · HTML · строка 335

> Note particularly that embedded HTML fragments should be within CDATA sections.  

---

### Q033 · Типы вопросов

Ограничение · `test`

**В одном абзаце студент должен выбрать вариант, вписать слово и ввести число. Какой тип вопроса подойдёт для теста и смогу ли я затем импортировать его из банка в элемент «Лекция»?**

I need a multiple choice field, a short text response and a number field inside a single passage. Which quiz question type fits, and can I later import it from the question bank into a Lesson?

**Эталонный ответ.** Подойдёт Embedded Answers (Cloze). Импорт вопросов Cloze из банка теста в элемент «Лекция» не поддерживается.

**Часть 1.** В одном вопросе Cloze можно совместить выбор варианта, короткий ответ и число.

[D17 · Embedded Answers (Cloze) question type](https://docs.moodle.org/405/en/index.php?title=Embedded_Answers_%28Cloze%29_question_type&oldid=150683) · Introduction · HTML · строка 327

> Embedded answers (Cloze) questions consist of a passage of text (in Moodle format) that has various answers embedded within it, including multiple choice, short answers and numerical answers.  

Допустимая альтернатива · [D14 · Question types](https://docs.moodle.org/405/en/index.php?title=Question_types&oldid=149313#Embedded_Answers_%28Cloze_Test_%2F_Gap_Fill%29) · Standard question types › Embedded Answers (Cloze Test / Gap Fill) · HTML · строки 405–406

> Embedded Answers (Cloze Test / Gap Fill)  
> These very flexible questions consist of a passage of text (in Moodle format) that has various answers embedded within it, including multiple choice, short answers and numerical answers.  

**Часть 2.** Импорт Cloze в Lesson из банка теста не поддерживается.

[D10 · Import questions](https://docs.moodle.org/405/en/index.php?title=Import_questions&oldid=146503#Lesson_module_process) · Importing questions from an existing file › Lesson module process · HTML · строка 377

> The Description and Cloze questions can not be imported from Quiz questions bank into a lesson  

---

### Q034 · Поведение вопросов

Расчёт · `test`

**В интерактивном вопросе с несколькими попытками я добавила четыре подсказки. Повторный запуск отключён. Сколько раз студент может ответить, если каждый раз ошибается, и как увидеть всю последовательность в Responses?**

I added four hints to an Interactive with multiple tries question. If the student keeps getting it wrong and redo is off, how many responses can they submit, and how can I see the entire sequence in Responses?

**Эталонный ответ.** Допустимы пять ответов на этот вопрос. К четырём подсказкам прибавляется первая попытка. В отчёте Responses выберите показ всех попыток ответа на вопрос (all tries).

**Часть 1.** Число попыток ответа на вопрос равно числу подсказок плюс один, минимум три.

[D15 · Question behaviours](https://docs.moodle.org/405/en/index.php?title=Question_behaviours&oldid=149741#How_questions_behave) · How questions behave · HTML · строка 349

> The number of tries the student gets is the number of hints in the question definition plus one, with a minimum of three.  

**Часть 2.** В Responses можно вывести все ответы студента на вопрос за одну попытку теста.

[D24 · Quiz responses report](https://docs.moodle.org/405/en/index.php?title=Quiz_responses_report&oldid=117168) · Introduction · HTML · строка 334

> For quizzes with interactive question behaviour, it is possible to display responses for the first, last or all tries a student makes:  

Допустимая альтернатива · [D22 · Quiz reports](https://docs.moodle.org/405/en/index.php?title=Quiz_reports&oldid=124945#Responses_report) · Responses report · HTML · строка 350

> For quizzes with interactive question behaviour, it is possible to display responses for the first, last or all tries a student makes:  

---

### Q035 · Отчёты и оценки

Диагностика · `test`

**В статистике красным выделен низкий Discrimination index. Доказывает ли это ошибку в ключе и как после исправления ключа предварительно увидеть изменения баллов, не меняя результаты студентов?**

A low Discrimination index is highlighted in red. Does that prove the answer key is wrong, and how can I preview the effect of a corrected key without changing students’ marks?

**Эталонный ответ.** Нет. Низкое значение служит поводом проверить вопрос, у него могут быть разные причины. Если ключ пришлось исправить, запустите пробный перерасчёт (dry run) в отчёте Grades.

**Часть 1.** Низкое значение показателя само по себе не доказывает ошибку в ключе.

[D25 · Quiz statistics report](https://docs.moodle.org/405/en/index.php?title=Quiz_statistics_report&oldid=150138#Finding_%27broken%27_questions) · Reasons to look at the statistics report › Finding 'broken' questions · HTML · строка 340

> Broken questions are not the only cause of a low Discrimination index, therefore further investigation is required. Moodle will highlight low values in the Discrimination index column with a red background.  

**Часть 2.** Пробный перерасчёт показывает изменения без записи в попытки.

[D23 · Quiz grades report](https://docs.moodle.org/405/en/index.php?title=Quiz_grades_report&oldid=150555#Regrading_attempts) · Grades report › Regrading attempts · HTML · строка 336

> A dry-run option provides an opportunity to preview the grade changes without affecting attempts.  

---

### Q036 · Банк вопросов и права

Порядок действий · `test`

**Исправляю ключ общего вопроса. В какой колонке банка видно число тестов с этим вопросом? Если там указано 4 и во всех есть попытки, сколько раз нужно запустить перерасчёт?**

I’m correcting the key for a shared question. Which bank column tells me how many quizzes use it? If it shows 4 and all have attempts, how many quizzes must I regrade separately?

**Эталонный ответ.** Посмотрите колонку Usage. Перерасчёт действует в пределах одного теста, поэтому для обновления всех результатов его нужно запустить отдельно в каждом из четырёх тестов.

**Часть 1.** В колонке Usage указано число тестов, где используется вопрос.

[D06 · Question bank](https://docs.moodle.org/405/en/index.php?title=Question_bank&oldid=150556#Question_bank_columns) · Question bank columns · HTML · строка 354

> Usage show the number of quizzes a question is used in, with a link to more specific details.  

**Часть 2.** Один запуск перерасчёта затрагивает только один тест.

[D03 · Building Quiz](https://docs.moodle.org/405/en/index.php?title=Building_Quiz&oldid=149302#Dealing_with_faulty_questions) · After quiz has been attempted › Dealing with faulty questions · HTML · строка 531

> Also, regrading will only affect one quiz at a time.  

---

### Q037 · Отчёты и оценки

Интерпретация · `test`

**Студент уже сдал тест и видит при просмотре результатов значок ответа с серой нижней половиной. Что это за тип вопроса? Как отображается и учитывается балл за него до проверки?**

While reviewing a submitted quiz, a student sees the bottom half of an answer tile in grey. Which question type does that denote on review, and how is its mark displayed and counted while grading is pending?

**Эталонный ответ.** При просмотре результата так обозначается эссе, требующее ручной проверки. До проверки в поле оценки стоит прочерк, а при подсчёте за этот вопрос учитывается ноль.

**Часть 1.** В режиме просмотра результата серая нижняя половина обозначает эссе с ручной проверкой.

[D04 · Using Quiz](https://docs.moodle.org/405/en/index.php?title=Using_Quiz&oldid=149739#How_students_review_a_quiz) · How students take a quiz › How students review a quiz · HTML · строка 365

> An essay question (requiring manual marking) is shown with the bottom half grey  

**Часть 2.** У непроверенного эссе отображается прочерк и учитывается нулевой балл.

[D21 · Essay question type](https://docs.moodle.org/405/en/index.php?title=Essay_question_type&oldid=148708#Question_grading) · Question grading · HTML · строка 380

> The essay question will not be assigned a grade until it has been reviewed by a teacher and manually graded. Until that happens, the student's grade will be counted as 0 and shown as a - (dash).  

---

### Q038 · Импорт и экспорт

Поиск правила · `dev`

**Готовлю конвертер вопросов на соответствие из GIFT в Moodle XML. Сколько пар должно быть как минимум во входном вопросе и каким XML-элементом оборачивать каждую пару?**

I’m converting matching questions from GIFT to Moodle XML. What is the minimum number of pairs in each source item, and which XML element should wrap each pair?

**Эталонный ответ.** В вопросе GIFT должно быть не менее трёх пар. В Moodle XML каждую пару помещают в отдельный элемент &lt;subquestion&gt;.

**Часть 1.** Для вопроса на соответствие в GIFT нужны как минимум три пары.

[D12 · GIFT format](https://docs.moodle.org/405/en/index.php?title=GIFT_format&oldid=144310#Matching) · Question format examples › Matching · HTML · строка 554

> Matching pairs begin with an equal sign (=) and are separated by this symbol "-&gt;". There must be at least three matching pairs.  

**Часть 2.** В Moodle XML отдельная пара записывается внутри &lt;subquestion&gt;.

[D13 · Moodle XML format](https://docs.moodle.org/405/en/index.php?title=Moodle_XML_format&oldid=148071#Matching) · Matching · HTML · строка 496

> Each pair is contained inside a &lt;subquestion&gt; tag.  

Допустимая альтернатива · [D13 · Moodle XML format](https://docs.moodle.org/405/en/index.php?title=Moodle_XML_format&oldid=148071#Matching) · Matching · HTML · строки 499–504

> &lt;subquestion&gt; &lt;text&gt;This is the 1st item in the 1st pair.&lt;/text&gt; &lt;answer&gt; &lt;text&gt;This is the 2nd item in the 1st pair.&lt;/text&gt; &lt;/answer&gt; &lt;/subquestion&gt;  

---

### Q039 · Типы вопросов

Настройка · `test`

**В двух вопросах типа «Вычисляемый» есть общая переменная. Какие два условия нужны для её синхронизации между задачами и сохранится ли значение при пересдаче с Each attempt builds on the last = Yes?**

Two calculated items share a wildcard. What two conditions must hold for synchronisation between the items, and will the value carry over to a retake with Each attempt builds on the last set to Yes?

**Эталонный ответ.** Задачи должны быть в одной категории и иметь одинаковое число наборов данных. При указанной настройке следующая попытка сохраняет значения случайных переменных предыдущей попытки.

**Часть 1.** Для синхронизации должны совпадать категория и количество наборов данных.

[D20 · Calculated question type](https://docs.moodle.org/405/en/index.php?title=Calculated_question_type&oldid=144718#Synchronization) · Synchronization · HTML · строка 759

> However the synchronization will work ONLY if the questions are kept in the SAME category and have the SAME NUMBER OF DATASETS .  

**Часть 2.** Продолжение предыдущей попытки сохраняет значения случайных переменных.

[D02 · Quiz settings](https://docs.moodle.org/405/en/index.php?title=Quiz_settings&oldid=150768#Question_behaviour) · Question behaviour · HTML · строка 418

> If this option is chosen then each attempt by a particular student uses the same questions in the same order, independent of randomization settings, and with the same values for questions with random variables.  

Допустимая альтернатива · [D02 · Quiz settings](https://docs.moodle.org/405/en/index.php?title=Quiz_settings&oldid=150768#Question_behaviour) · Question behaviour · HTML · строка 419

> In other words, if the option is set to Yes, the new attempt is just a continuation of the previous one. Students simply resume their previous attempt with the exact same questions and same values for questions with random variables, and their score as it was.  

---

### Q040 · Импорт и экспорт

Диагностика · `test`

**Генерирую «Краткий ответ» в Moodle XML. Маска &&#35;42; с нулевым баллом перехватывает даже правильные ответы. Какой тег повторять для вариантов и почему важно, где стоит маска?**

I’m generating a Short Answer item in Moodle XML. My zero-credit catch-all &&#35;42; matches even correct answers. Which tag should I repeat for alternatives, and why does the wildcard position matter?

**Эталонный ответ.** Для каждого варианта создайте отдельный тег &lt;answer&gt;. Сначала перечислите конкретные ответы, а &&#35;42; поставьте последней. Проверка останавливается на первом совпадении.

**Часть 1.** Каждому варианту краткого ответа соответствует свой элемент &lt;answer&gt;.

[D13 · Moodle XML format](https://docs.moodle.org/405/en/index.php?title=Moodle_XML_format&oldid=148071#Short_answer) · Short answer · HTML · строка 461

> The short answer question type supports alternative correct responses, each with its own weighting and feedback. The Moodle XML format uses one &lt;answer&gt; tag for each of the alternative correct answers.  

**Часть 2.** Варианты проверяются по порядку до первого совпадения, поэтому общую маску ставят последней.

[D19 · Short-Answer question type](https://docs.moodle.org/405/en/index.php?title=Short-Answer_question_type&oldid=143597#Wildcard_usage) · Wildcard usage · HTML · строка 374

> The order of the answers is important. The answers are evaluated from 1st to last. When a match is found the process stops. If no match is found the question is scored wrong and the general response is used. It is a good practice to put a wild card as the last answer so the evaluation process knows what to do when nothing above it matches.  

---

Цитаты из документации MoodleDocs 4.5 принадлежат авторам соответствующих страниц. Использован англоязычный снимок Wimski от 10 октября 2025 года. Документация распространяется по GNU GPL с учётом исключений, указанных на страницах.
