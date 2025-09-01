from controller import Robot

robot=Robot()
print("Manual drive controller started!")

while robot.step(int(robot.getBasicTimeSteps())) !=-1:
    pass